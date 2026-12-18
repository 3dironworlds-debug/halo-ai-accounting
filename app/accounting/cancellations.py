from __future__ import annotations

from app.db import connect
from app.accounting.journal import JournalInput, JournalLineInput, create_journal
from app.core.security import require_permission
from app.core.audit import log_action


def _reverse_journal(conn, original_journal_id: int, reverse_date: str, description: str, source_type: str, source_id: int) -> int:
    header = conn.execute(
        "SELECT * FROM journal_headers WHERE id = ?",
        (int(original_journal_id),),
    ).fetchone()
    if header is None:
        raise ValueError("سند اصلی برای برگشت پیدا نشد.")

    lines = conn.execute(
        """
        SELECT l.*, a.code AS account_code
        FROM journal_lines l
        JOIN accounts a ON a.id = l.account_id
        WHERE l.header_id = ?
        ORDER BY l.line_no
        """,
        (int(original_journal_id),),
    ).fetchall()

    if not lines:
        raise ValueError("سند اصلی بدون ردیف است و قابل برگشت نیست.")

    reverse_lines: list[JournalLineInput] = []
    for line in lines:
        reverse_lines.append(
            JournalLineInput(
                account_code=line["account_code"],
                description=f"برگشت: {line['description'] or description}",
                debit=float(line["credit"] or 0),
                credit=float(line["debit"] or 0),
                party_id=line["party_id"],
            )
        )

    return create_journal(
        JournalInput(
            doc_date=reverse_date.strip(),
            description=description,
            source_type=source_type,
            source_id=int(source_id),
            lines=reverse_lines,
        ),
        status="posted",
        conn_override=conn,
    )


def cancel_invoice(invoice_id: int, cancel_date: str, reason: str) -> int:
    require_permission("cancel_operations")
    if not reason.strip():
        raise ValueError("دلیل ابطال الزامی است.")
    if not cancel_date.strip():
        raise ValueError("تاریخ ابطال الزامی است.")

    conn = connect()
    try:
        header = conn.execute(
            "SELECT * FROM invoice_headers WHERE id = ?",
            (int(invoice_id),),
        ).fetchone()
        if header is None:
            raise ValueError("فاکتور پیدا نشد.")
        if header["status"] == "cancelled":
            raise ValueError("این فاکتور قبلاً ابطال شده است.")
        if not header["journal_header_id"]:
            raise ValueError("فاکتور بدون سند حسابداری قابل ابطال خودکار نیست.")

        invoice_type = header["invoice_type"]
        source_type = "cancel_sales_invoice" if invoice_type == "sales" else "cancel_purchase_invoice"
        desc = f"ابطال فاکتور {'فروش' if invoice_type == 'sales' else 'خرید'} شماره {header['invoice_no']} - {reason.strip()}"

        reversal_journal_id = _reverse_journal(
            conn,
            int(header["journal_header_id"]),
            cancel_date,
            desc,
            source_type,
            int(invoice_id),
        )

        movements = conn.execute(
            """
            SELECT *
            FROM inventory_movements
            WHERE source_type IN ('sales_invoice', 'purchase_invoice')
              AND source_id = ?
            ORDER BY id
            """,
            (int(invoice_id),),
        ).fetchall()

        for movement in movements:
            conn.execute(
                """
                INSERT INTO inventory_movements(
                    movement_date, warehouse_id, product_id, source_type, source_id,
                    quantity_in, quantity_out, unit_cost, description
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cancel_date.strip(),
                    int(movement["warehouse_id"]),
                    int(movement["product_id"]),
                    "cancel_invoice",
                    int(invoice_id),
                    float(movement["quantity_out"] or 0),
                    float(movement["quantity_in"] or 0),
                    float(movement["unit_cost"] or 0),
                    f"حرکت معکوس بابت ابطال فاکتور {header['invoice_no']}",
                ),
            )

        conn.execute(
            """
            UPDATE invoice_headers
            SET status = 'cancelled',
                cancelled_at = CURRENT_TIMESTAMP,
                cancel_reason = ?,
                reversal_journal_header_id = ?
            WHERE id = ?
            """,
            (reason.strip(), reversal_journal_id, int(invoice_id)),
        )

        conn.commit()
        log_action(
            "cancel",
            "invoice",
            int(invoice_id),
            {
                "invoice_type": invoice_type,
                "invoice_no": header["invoice_no"],
                "reversal_journal_id": reversal_journal_id,
                "reason": reason.strip(),
            },
        )
        return reversal_journal_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def cancel_receipt_payment(rp_id: int, cancel_date: str, reason: str) -> int:
    require_permission("cancel_operations")
    if not reason.strip():
        raise ValueError("دلیل ابطال الزامی است.")
    if not cancel_date.strip():
        raise ValueError("تاریخ ابطال الزامی است.")

    conn = connect()
    try:
        rp = conn.execute("SELECT * FROM receipts_payments WHERE id = ?", (int(rp_id),)).fetchone()
        if rp is None:
            raise ValueError("دریافت/پرداخت پیدا نشد.")
        if rp["status"] == "cancelled":
            raise ValueError("این دریافت/پرداخت قبلاً ابطال شده است.")
        if not rp["journal_header_id"]:
            raise ValueError("دریافت/پرداخت بدون سند حسابداری قابل ابطال خودکار نیست.")

        desc = f"ابطال دریافت/پرداخت شماره {rp['rp_no']} - {reason.strip()}"
        reversal_journal_id = _reverse_journal(
            conn,
            int(rp["journal_header_id"]),
            cancel_date,
            desc,
            "cancel_receipt_payment",
            int(rp_id),
        )

        conn.execute(
            """
            UPDATE receipts_payments
            SET status = 'cancelled',
                cancelled_at = CURRENT_TIMESTAMP,
                cancel_reason = ?,
                reversal_journal_header_id = ?
            WHERE id = ?
            """,
            (reason.strip(), reversal_journal_id, int(rp_id)),
        )

        conn.commit()
        log_action(
            "cancel",
            "receipt_payment",
            int(rp_id),
            {"rp_no": rp["rp_no"], "reversal_journal_id": reversal_journal_id, "reason": reason.strip()},
        )
        return reversal_journal_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def cancel_check(check_id: int, cancel_date: str, reason: str) -> int | None:
    require_permission("cancel_operations")
    if not reason.strip():
        raise ValueError("دلیل ابطال الزامی است.")
    if not cancel_date.strip():
        raise ValueError("تاریخ ابطال الزامی است.")

    conn = connect()
    try:
        check = conn.execute("SELECT * FROM check_records WHERE id = ?", (int(check_id),)).fetchone()
        if check is None:
            raise ValueError("چک پیدا نشد.")
        if check["status"] == "cancelled":
            raise ValueError("این چک قبلاً ابطال شده است.")

        reversal_journal_id = None
        if check["status"] in {"collected", "paid"} and check["journal_header_id"]:
            desc = f"ابطال چک شماره {check['check_no']} - {reason.strip()}"
            reversal_journal_id = _reverse_journal(
                conn,
                int(check["journal_header_id"]),
                cancel_date,
                desc,
                "cancel_check",
                int(check_id),
            )

        conn.execute(
            """
            UPDATE check_records
            SET status = 'cancelled',
                cancelled_at = CURRENT_TIMESTAMP,
                cancel_reason = ?,
                reversal_journal_header_id = ?
            WHERE id = ?
            """,
            (reason.strip(), reversal_journal_id, int(check_id)),
        )

        conn.commit()
        log_action(
            "cancel",
            "check",
            int(check_id),
            {"check_no": check["check_no"], "reversal_journal_id": reversal_journal_id, "reason": reason.strip()},
        )
        return reversal_journal_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_cancel_candidates(limit: int = 300) -> list[dict]:
    conn = connect()
    try:
        rows: list[dict] = []

        invoices = conn.execute(
            """
            SELECT
                CASE WHEN h.invoice_type = 'sales' THEN 'sales_invoice' ELSE 'purchase_invoice' END AS entity_type,
                h.id AS entity_id,
                h.invoice_no AS doc_no,
                h.invoice_date AS doc_date,
                p.name AS party_name,
                h.total_net AS amount,
                h.status AS status,
                h.description AS description
            FROM invoice_headers h
            JOIN parties p ON p.id = h.party_id
            ORDER BY h.id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        rows.extend(dict(row) for row in invoices)

        rps = conn.execute(
            """
            SELECT
                'receipt_payment' AS entity_type,
                rp.id AS entity_id,
                rp.rp_no AS doc_no,
                rp.rp_date AS doc_date,
                COALESCE(p.name, '-') AS party_name,
                rp.amount AS amount,
                COALESCE(rp.status, 'posted') AS status,
                rp.description AS description
            FROM receipts_payments rp
            LEFT JOIN parties p ON p.id = rp.party_id
            ORDER BY rp.id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        rows.extend(dict(row) for row in rps)

        checks = conn.execute(
            """
            SELECT
                'check' AS entity_type,
                c.id AS entity_id,
                c.check_no AS doc_no,
                c.due_date AS doc_date,
                p.name AS party_name,
                c.amount AS amount,
                c.status AS status,
                c.description AS description
            FROM check_records c
            JOIN parties p ON p.id = c.party_id
            ORDER BY c.id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        rows.extend(dict(row) for row in checks)

        rows.sort(key=lambda r: str(r.get("doc_date") or ""), reverse=True)
        return rows[: int(limit)]
    finally:
        conn.close()


def get_cancel_target_details(entity_type: str, entity_id: int) -> str:
    conn = connect()
    try:
        if entity_type in {"sales_invoice", "purchase_invoice"}:
            row = conn.execute(
                """
                SELECT h.*, p.code AS party_code, p.name AS party_name, j.doc_no AS journal_doc_no, rj.doc_no AS reversal_doc_no
                FROM invoice_headers h
                JOIN parties p ON p.id = h.party_id
                LEFT JOIN journal_headers j ON j.id = h.journal_header_id
                LEFT JOIN journal_headers rj ON rj.id = h.reversal_journal_header_id
                WHERE h.id = ?
                """,
                (int(entity_id),),
            ).fetchone()
            if row is None:
                raise ValueError("فاکتور پیدا نشد.")
            return "\n".join([
                f"نوع: {entity_type}",
                f"شناسه: {row['id']}",
                f"شماره: {row['invoice_no']}",
                f"تاریخ: {row['invoice_date']}",
                f"طرف حساب: {row['party_code']} - {row['party_name']}",
                f"مبلغ خالص: {row['total_net']}",
                f"وضعیت: {row['status']}",
                f"سند اصلی: {row['journal_doc_no'] or '-'}",
                f"سند معکوس: {row['reversal_doc_no'] or '-'}",
                f"دلیل ابطال: {row['cancel_reason'] or '-'}",
            ])

        if entity_type == "receipt_payment":
            row = conn.execute(
                """
                SELECT rp.*, p.code AS party_code, p.name AS party_name, j.doc_no AS journal_doc_no, rj.doc_no AS reversal_doc_no
                FROM receipts_payments rp
                LEFT JOIN parties p ON p.id = rp.party_id
                LEFT JOIN journal_headers j ON j.id = rp.journal_header_id
                LEFT JOIN journal_headers rj ON rj.id = rp.reversal_journal_header_id
                WHERE rp.id = ?
                """,
                (int(entity_id),),
            ).fetchone()
            if row is None:
                raise ValueError("دریافت/پرداخت پیدا نشد.")
            return "\n".join([
                "نوع: receipt_payment",
                f"شناسه: {row['id']}",
                f"شماره: {row['rp_no']}",
                f"تاریخ: {row['rp_date']}",
                f"طرف حساب: {row['party_code'] or '-'} - {row['party_name'] or '-'}",
                f"مبلغ: {row['amount']}",
                f"وضعیت: {row['status']}",
                f"سند اصلی: {row['journal_doc_no'] or '-'}",
                f"سند معکوس: {row['reversal_doc_no'] or '-'}",
                f"دلیل ابطال: {row['cancel_reason'] or '-'}",
            ])

        if entity_type == "check":
            row = conn.execute(
                """
                SELECT c.*, p.code AS party_code, p.name AS party_name, j.doc_no AS journal_doc_no, rj.doc_no AS reversal_doc_no
                FROM check_records c
                JOIN parties p ON p.id = c.party_id
                LEFT JOIN journal_headers j ON j.id = c.journal_header_id
                LEFT JOIN journal_headers rj ON rj.id = c.reversal_journal_header_id
                WHERE c.id = ?
                """,
                (int(entity_id),),
            ).fetchone()
            if row is None:
                raise ValueError("چک پیدا نشد.")
            return "\n".join([
                "نوع: check",
                f"شناسه: {row['id']}",
                f"شماره چک: {row['check_no']}",
                f"نوع چک: {row['check_type']}",
                f"سررسید: {row['due_date']}",
                f"طرف حساب: {row['party_code']} - {row['party_name']}",
                f"مبلغ: {row['amount']}",
                f"وضعیت: {row['status']}",
                f"سند اصلی: {row['journal_doc_no'] or '-'}",
                f"سند معکوس: {row['reversal_doc_no'] or '-'}",
                f"دلیل ابطال: {row['cancel_reason'] or '-'}",
            ])

        raise ValueError("نوع عملیات معتبر نیست.")
    finally:
        conn.close()


def cancel_entity(entity_type: str, entity_id: int, cancel_date: str, reason: str) -> int | None:
    if entity_type in {"sales_invoice", "purchase_invoice"}:
        return cancel_invoice(entity_id, cancel_date, reason)
    if entity_type == "receipt_payment":
        return cancel_receipt_payment(entity_id, cancel_date, reason)
    if entity_type == "check":
        return cancel_check(entity_id, cancel_date, reason)
    raise ValueError("نوع عملیات قابل ابطال نیست.")
