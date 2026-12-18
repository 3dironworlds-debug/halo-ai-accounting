from __future__ import annotations

import csv
from pathlib import Path
from app.config import DATA_DIR
from app.db import connect
from app.core.security import get_current_user_id, get_user
from app.core.audit import log_action


def exports_dir() -> Path:
    out = DATA_DIR / "exports"
    out.mkdir(parents=True, exist_ok=True)
    return out


def next_shift_no(conn) -> str:
    row = conn.execute("SELECT COUNT(*) AS c FROM pos_shifts").fetchone()
    return f"SHIFT-{int(row['c'] or 0) + 1:06d}"


def get_active_shift(user_id: int | None = None) -> dict | None:
    uid = int(user_id or get_current_user_id())
    conn = connect()
    try:
        row = conn.execute(
            """
            SELECT s.*, u.username, u.display_name, cb.code AS cash_bank_code, cb.title AS cash_bank_title
            FROM pos_shifts s
            JOIN app_users u ON u.id = s.user_id
            LEFT JOIN cash_bank_accounts cb ON cb.id = s.cash_bank_id
            WHERE s.user_id = ? AND s.status = 'open'
            ORDER BY s.id DESC
            LIMIT 1
            """,
            (uid,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def open_shift(cash_bank_id: int | None, opening_cash: float, open_note: str = "") -> int:
    uid = get_current_user_id()
    existing = get_active_shift(uid)
    if existing:
        raise ValueError("برای این کاربر یک شیفت باز وجود دارد. ابتدا همان شیفت را ببندید.")

    conn = connect()
    try:
        no = next_shift_no(conn)
        cur = conn.execute(
            """
            INSERT INTO pos_shifts(shift_no, user_id, cash_bank_id, opening_cash, open_note, status)
            VALUES (?, ?, ?, ?, ?, 'open')
            """,
            (no, uid, cash_bank_id, float(opening_cash or 0), open_note.strip()),
        )
        conn.commit()
        shift_id = int(cur.lastrowid)
        log_action("open", "pos_shift", shift_id, {"shift_no": no, "opening_cash": opening_cash})
        return shift_id
    finally:
        conn.close()


def list_shifts(limit: int = 200) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT s.*, u.username, u.display_name, cb.code AS cash_bank_code, cb.title AS cash_bank_title
            FROM pos_shifts s
            JOIN app_users u ON u.id = s.user_id
            LEFT JOIN cash_bank_accounts cb ON cb.id = s.cash_bank_id
            ORDER BY s.id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def pos_sales_between(start_time: str, end_time: str | None = None) -> list[dict]:
    conn = connect()
    try:
        params = [start_time]
        where_end = ""
        if end_time:
            where_end = "AND h.created_at <= ?"
            params.append(end_time)

        rows = conn.execute(
            f"""
            SELECT
                h.id AS invoice_id,
                h.invoice_no,
                h.invoice_date,
                h.created_at,
                h.total_gross,
                h.total_discount,
                h.total_net,
                h.status,
                p.code AS party_code,
                p.name AS party_name
            FROM invoice_headers h
            JOIN parties p ON p.id = h.party_id
            WHERE h.invoice_type = 'sales'
              AND h.status <> 'cancelled'
              AND h.description LIKE '%POS%'
              AND h.created_at >= ?
              {where_end}
            ORDER BY h.created_at, h.id
            """,
            tuple(params),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def pos_receipts_between(start_time: str, end_time: str | None = None) -> list[dict]:
    conn = connect()
    try:
        params = [start_time]
        where_end = ""
        if end_time:
            where_end = "AND rp.created_at <= ?"
            params.append(end_time)

        rows = conn.execute(
            f"""
            SELECT
                rp.id AS rp_id,
                rp.rp_no,
                rp.rp_date,
                rp.created_at,
                rp.amount,
                rp.status,
                rp.description,
                p.code AS party_code,
                p.name AS party_name,
                cb.code AS cash_bank_code,
                cb.title AS cash_bank_title
            FROM receipts_payments rp
            LEFT JOIN parties p ON p.id = rp.party_id
            JOIN cash_bank_accounts cb ON cb.id = rp.cash_bank_id
            WHERE rp.rp_type = 'receipt_customer'
              AND COALESCE(rp.status, 'posted') <> 'cancelled'
              AND rp.description LIKE '%فروش سریع%'
              AND rp.created_at >= ?
              {where_end}
            ORDER BY rp.created_at, rp.id
            """,
            tuple(params),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def shift_summary(shift_id: int) -> dict:
    conn = connect()
    try:
        shift = conn.execute(
            """
            SELECT s.*, u.username, u.display_name, cb.code AS cash_bank_code, cb.title AS cash_bank_title
            FROM pos_shifts s
            JOIN app_users u ON u.id = s.user_id
            LEFT JOIN cash_bank_accounts cb ON cb.id = s.cash_bank_id
            WHERE s.id = ?
            """,
            (int(shift_id),),
        ).fetchone()
        if not shift:
            raise ValueError("شیفت پیدا نشد.")

        start = shift["opened_at"]
        end = shift["closed_at"]
        sales = pos_sales_between(start, end)
        receipts = pos_receipts_between(start, end)

        total_sales = sum(float(r["total_net"] or 0) for r in sales)
        total_receipts = sum(float(r["amount"] or 0) for r in receipts)
        opening_cash = float(shift["opening_cash"] or 0)
        expected_cash = opening_cash + total_receipts
        counted_cash = shift["counted_cash"]
        difference = None if counted_cash is None else float(counted_cash) - expected_cash

        return {
            "shift": dict(shift),
            "sales_count": len(sales),
            "receipt_count": len(receipts),
            "total_sales": total_sales,
            "total_receipts": total_receipts,
            "opening_cash": opening_cash,
            "expected_cash": expected_cash,
            "counted_cash": counted_cash,
            "difference_amount": difference,
            "sales": sales,
            "receipts": receipts,
        }
    finally:
        conn.close()


def close_shift(shift_id: int, counted_cash: float, close_note: str = "") -> dict:
    summary = shift_summary(int(shift_id))
    shift = summary["shift"]
    if shift["status"] != "open":
        raise ValueError("این شیفت قبلاً بسته شده است.")

    expected_cash = float(summary["expected_cash"] or 0)
    difference = float(counted_cash or 0) - expected_cash

    conn = connect()
    try:
        conn.execute(
            """
            UPDATE pos_shifts
            SET closed_at = CURRENT_TIMESTAMP,
                counted_cash = ?,
                expected_cash = ?,
                difference_amount = ?,
                close_note = ?,
                status = 'closed'
            WHERE id = ?
            """,
            (float(counted_cash or 0), expected_cash, difference, close_note.strip(), int(shift_id)),
        )
        conn.commit()
        log_action("close", "pos_shift", int(shift_id), {
            "shift_no": shift["shift_no"],
            "expected_cash": expected_cash,
            "counted_cash": counted_cash,
            "difference": difference,
        })
    finally:
        conn.close()

    return shift_summary(int(shift_id))


def export_shift_summary_csv(shift_id: int) -> Path:
    summary = shift_summary(int(shift_id))
    shift = summary["shift"]
    path = exports_dir() / f"pos_shift_{shift['shift_no']}.csv"

    rows = [
        {"section": "summary", "key": "shift_no", "value": shift["shift_no"]},
        {"section": "summary", "key": "user", "value": shift["display_name"]},
        {"section": "summary", "key": "opened_at", "value": shift["opened_at"]},
        {"section": "summary", "key": "closed_at", "value": shift["closed_at"] or ""},
        {"section": "summary", "key": "opening_cash", "value": summary["opening_cash"]},
        {"section": "summary", "key": "total_sales", "value": summary["total_sales"]},
        {"section": "summary", "key": "total_receipts", "value": summary["total_receipts"]},
        {"section": "summary", "key": "expected_cash", "value": summary["expected_cash"]},
        {"section": "summary", "key": "counted_cash", "value": summary["counted_cash"] or ""},
        {"section": "summary", "key": "difference_amount", "value": summary["difference_amount"] if summary["difference_amount"] is not None else ""},
    ]

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["section", "key", "value"])
        writer.writeheader()
        writer.writerows(rows)

    return path


def daily_pos_sales_report(date_text: str) -> dict:
    # This uses Persian date text stored in invoice_date for the operational date.
    conn = connect()
    try:
        sales = conn.execute(
            """
            SELECT
                h.id AS invoice_id,
                h.invoice_no,
                h.invoice_date,
                h.created_at,
                h.total_net,
                h.status,
                p.code AS party_code,
                p.name AS party_name
            FROM invoice_headers h
            JOIN parties p ON p.id = h.party_id
            WHERE h.invoice_type = 'sales'
              AND h.status <> 'cancelled'
              AND h.description LIKE '%POS%'
              AND h.invoice_date = ?
            ORDER BY h.created_at, h.id
            """,
            (date_text.strip(),),
        ).fetchall()

        receipts = conn.execute(
            """
            SELECT
                rp.id AS rp_id,
                rp.rp_no,
                rp.rp_date,
                rp.created_at,
                rp.amount,
                COALESCE(rp.status, 'posted') AS status,
                cb.title AS cash_bank_title
            FROM receipts_payments rp
            JOIN cash_bank_accounts cb ON cb.id = rp.cash_bank_id
            WHERE rp.rp_type = 'receipt_customer'
              AND COALESCE(rp.status, 'posted') <> 'cancelled'
              AND rp.description LIKE '%فروش سریع%'
              AND rp.rp_date = ?
            ORDER BY rp.created_at, rp.id
            """,
            (date_text.strip(),),
        ).fetchall()

        sales_rows = [dict(r) for r in sales]
        receipt_rows = [dict(r) for r in receipts]

        return {
            "date": date_text.strip(),
            "sales": sales_rows,
            "receipts": receipt_rows,
            "sales_count": len(sales_rows),
            "receipt_count": len(receipt_rows),
            "total_sales": sum(float(r["total_net"] or 0) for r in sales_rows),
            "total_receipts": sum(float(r["amount"] or 0) for r in receipt_rows),
        }
    finally:
        conn.close()


def export_daily_pos_sales_csv(date_text: str) -> Path:
    report = daily_pos_sales_report(date_text)
    safe_date = date_text.replace("/", "-").replace("\\", "-")
    path = exports_dir() / f"daily_pos_sales_{safe_date}.csv"

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["type", "no", "date", "created_at", "party_or_bank", "amount"])
        writer.writeheader()
        for r in report["sales"]:
            writer.writerow({
                "type": "sale",
                "no": r["invoice_no"],
                "date": r["invoice_date"],
                "created_at": r["created_at"],
                "party_or_bank": r["party_name"],
                "amount": r["total_net"],
            })
        for r in report["receipts"]:
            writer.writerow({
                "type": "receipt",
                "no": r["rp_no"],
                "date": r["rp_date"],
                "created_at": r["created_at"],
                "party_or_bank": r["cash_bank_title"],
                "amount": r["amount"],
            })

    return path
