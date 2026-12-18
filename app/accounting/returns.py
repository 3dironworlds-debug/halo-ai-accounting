from __future__ import annotations

from dataclasses import dataclass

from app.db import connect
from app.accounting.invoices import SALES_AR_ACCOUNT, SALES_REVENUE_ACCOUNT, PURCHASE_AP_ACCOUNT, INVENTORY_ACCOUNT
from app.accounting.journal import JournalInput, JournalLineInput, create_journal
from app.accounting.inventory_controls import current_stock_balance
from app.core.audit import log_action
from app.core.security import require_permission


VALID_RETURN_TYPES = {"sales_return", "purchase_return"}


@dataclass(frozen=True)
class ReturnLineInput:
    original_line_id: int
    quantity: float
    discount: float = 0


@dataclass(frozen=True)
class ReturnInput:
    return_type: str
    return_date: str
    original_invoice_id: int
    description: str
    lines: list[ReturnLineInput]


def calculate_return_line(quantity: float, unit_price: float, discount: float = 0) -> dict:
    gross = float(quantity) * float(unit_price)
    disc = float(discount or 0)
    return {
        "gross_amount": round(gross, 2),
        "discount": round(disc, 2),
        "net_amount": round(gross - disc, 2),
    }


def original_invoice_type_for_return(return_type: str) -> str:
    if return_type == "sales_return":
        return "sales"
    if return_type == "purchase_return":
        return "purchase"
    raise ValueError("نوع برگشت معتبر نیست.")


def list_returnable_invoices(return_type: str, limit: int = 200) -> list[dict]:
    invoice_type = original_invoice_type_for_return(return_type)
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT h.*, p.code AS party_code, p.name AS party_name, w.title AS warehouse_title
            FROM invoice_headers h
            JOIN parties p ON p.id = h.party_id
            LEFT JOIN warehouses w ON w.id = h.warehouse_id
            WHERE h.invoice_type = ?
              AND h.status <> 'cancelled'
            ORDER BY h.invoice_no DESC
            LIMIT ?
            """,
            (invoice_type, int(limit)),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_invoice_return_context(invoice_id: int, return_type: str) -> dict:
    invoice_type = original_invoice_type_for_return(return_type)
    conn = connect()
    try:
        header = conn.execute(
            """
            SELECT h.*, p.code AS party_code, p.name AS party_name, w.title AS warehouse_title
            FROM invoice_headers h
            JOIN parties p ON p.id = h.party_id
            LEFT JOIN warehouses w ON w.id = h.warehouse_id
            WHERE h.id = ? AND h.invoice_type = ?
            """,
            (int(invoice_id), invoice_type),
        ).fetchone()
        if header is None:
            raise ValueError("فاکتور اصلی پیدا نشد.")

        lines = conn.execute(
            """
            SELECT
                l.*,
                p.code AS product_code,
                p.title AS product_title,
                p.unit,
                p.stock_tracking,
                COALESCE(SUM(rl.quantity), 0) AS returned_quantity
            FROM invoice_lines l
            JOIN products p ON p.id = l.product_id
            LEFT JOIN return_lines rl ON rl.original_line_id = l.id
            LEFT JOIN return_headers rh ON rh.id = rl.header_id AND rh.status <> 'cancelled'
            WHERE l.header_id = ?
            GROUP BY l.id
            ORDER BY l.line_no
            """,
            (int(invoice_id),),
        ).fetchall()

        result_lines = []
        for row in lines:
            d = dict(row)
            d["remaining_quantity"] = max(0.0, float(d["quantity"] or 0) - float(d["returned_quantity"] or 0))
            result_lines.append(d)

        return {"header": dict(header), "lines": result_lines}
    finally:
        conn.close()


def list_returns(return_type: str | None = None, limit: int = 200) -> list[dict]:
    conn = connect()
    try:
        params: list = []
        where = ""
        if return_type:
            where = "WHERE rh.return_type = ?"
            params.append(return_type)

        rows = conn.execute(
            f"""
            SELECT
                rh.*,
                p.code AS party_code,
                p.name AS party_name,
                ih.invoice_no AS original_invoice_no,
                ih.invoice_type AS original_invoice_type,
                j.doc_no AS journal_doc_no
            FROM return_headers rh
            JOIN parties p ON p.id = rh.party_id
            JOIN invoice_headers ih ON ih.id = rh.original_invoice_id
            LEFT JOIN journal_headers j ON j.id = rh.journal_header_id
            {where}
            ORDER BY rh.id DESC
            LIMIT ?
            """,
            tuple(params + [int(limit)]),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_return(return_input: ReturnInput) -> int:
    require_permission("create_invoice")

    if return_input.return_type not in VALID_RETURN_TYPES:
        raise ValueError("نوع برگشت معتبر نیست.")
    if not return_input.return_date.strip():
        raise ValueError("تاریخ برگشت الزامی است.")
    if not return_input.lines:
        raise ValueError("حداقل یک ردیف برگشت لازم است.")

    invoice_type = original_invoice_type_for_return(return_input.return_type)
    conn = connect()

    try:
        header = conn.execute(
            "SELECT * FROM invoice_headers WHERE id = ? AND invoice_type = ? AND status <> 'cancelled'",
            (int(return_input.original_invoice_id), invoice_type),
        ).fetchone()
        if header is None:
            raise ValueError("فاکتور اصلی معتبر نیست یا ابطال شده است.")

        return_no = int(
            conn.execute(
                "SELECT COALESCE(MAX(return_no), 0) + 1 AS n FROM return_headers WHERE return_type = ?",
                (return_input.return_type,),
            ).fetchone()["n"]
        )

        original_lines_by_id = {}
        context = get_invoice_return_context(int(return_input.original_invoice_id), return_input.return_type)
        for line in context["lines"]:
            original_lines_by_id[int(line["id"])] = line

        normalized_lines = []
        errors: list[str] = []
        total_gross = 0.0
        total_discount = 0.0
        total_net = 0.0

        for i, line in enumerate(return_input.lines, start=1):
            original = original_lines_by_id.get(int(line.original_line_id))
            if original is None:
                errors.append(f"ردیف {i}: ردیف اصلی پیدا نشد.")
                continue

            qty = float(line.quantity or 0)
            discount = float(line.discount or 0)
            remaining = float(original["remaining_quantity"] or 0)

            if qty <= 0:
                continue
            if qty > remaining:
                errors.append(
                    f"ردیف {i}: تعداد برگشتی بیشتر از مانده قابل برگشت است. "
                    f"قابل برگشت: {remaining:g}"
                )
                continue

            if return_input.return_type == "purchase_return":
                if int(original["stock_tracking"] or 0):
                    warehouse_id = header["warehouse_id"]
                    stock = current_stock_balance(int(warehouse_id), int(original["product_id"])) if warehouse_id else 0
                    if qty > stock:
                        errors.append(
                            f"ردیف {i}: موجودی کافی برای برگشت خرید وجود ندارد. "
                            f"موجودی: {stock:g} | برگشت: {qty:g}"
                        )
                        continue

            calc = calculate_return_line(qty, float(original["unit_price"] or 0), discount)
            if calc["net_amount"] <= 0:
                errors.append(f"ردیف {i}: مبلغ خالص برگشت معتبر نیست.")
                continue

            normalized_lines.append((original, qty, discount, calc))
            total_gross += calc["gross_amount"]
            total_discount += calc["discount"]
            total_net += calc["net_amount"]

        if errors:
            raise ValueError("\n".join(errors))
        if not normalized_lines or total_net <= 0:
            raise ValueError("هیچ ردیف معتبری برای برگشت وارد نشده است.")

        cur = conn.execute(
            """
            INSERT INTO return_headers(
                return_no, return_type, return_date, original_invoice_id, party_id, warehouse_id,
                description, status, total_gross, total_discount, total_net
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'posted', ?, ?, ?)
            """,
            (
                return_no,
                return_input.return_type,
                return_input.return_date.strip(),
                int(return_input.original_invoice_id),
                int(header["party_id"]),
                header["warehouse_id"],
                return_input.description.strip(),
                round(total_gross, 2),
                round(total_discount, 2),
                round(total_net, 2),
            ),
        )
        return_id = int(cur.lastrowid)

        for line_no, (original, qty, discount, calc) in enumerate(normalized_lines, start=1):
            conn.execute(
                """
                INSERT INTO return_lines(
                    header_id, line_no, original_line_id, product_id, description,
                    quantity, unit_price, discount, gross_amount, net_amount
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    return_id,
                    line_no,
                    int(original["id"]),
                    int(original["product_id"]),
                    f"برگشت ردیف {original['line_no']} فاکتور {header['invoice_no']}",
                    float(qty),
                    float(original["unit_price"] or 0),
                    float(discount),
                    calc["gross_amount"],
                    calc["net_amount"],
                ),
            )

            if int(original["stock_tracking"] or 0) and header["warehouse_id"]:
                if return_input.return_type == "sales_return":
                    conn.execute(
                        """
                        INSERT INTO inventory_movements(
                            movement_date, warehouse_id, product_id, source_type, source_id,
                            quantity_in, quantity_out, unit_cost, description
                        )
                        VALUES (?, ?, ?, 'sales_return', ?, ?, 0, ?, ?)
                        """,
                        (
                            return_input.return_date.strip(),
                            int(header["warehouse_id"]),
                            int(original["product_id"]),
                            return_id,
                            float(qty),
                            float(original["unit_price"] or 0),
                            f"ورود بابت برگشت از فروش شماره {return_no}",
                        ),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO inventory_movements(
                            movement_date, warehouse_id, product_id, source_type, source_id,
                            quantity_in, quantity_out, unit_cost, description
                        )
                        VALUES (?, ?, ?, 'purchase_return', ?, 0, ?, ?, ?)
                        """,
                        (
                            return_input.return_date.strip(),
                            int(header["warehouse_id"]),
                            int(original["product_id"]),
                            return_id,
                            float(qty),
                            float(original["unit_price"] or 0),
                            f"خروج بابت برگشت از خرید شماره {return_no}",
                        ),
                    )

        if return_input.return_type == "sales_return":
            journal = JournalInput(
                doc_date=return_input.return_date.strip(),
                description=f"ثبت برگشت از فروش شماره {return_no} بابت فاکتور {header['invoice_no']}",
                source_type="sales_return",
                source_id=return_id,
                lines=[
                    JournalLineInput(SALES_REVENUE_ACCOUNT, f"کاهش درآمد فروش بابت برگشت {return_no}", total_net, 0, int(header["party_id"])),
                    JournalLineInput(SALES_AR_ACCOUNT, f"کاهش حساب دریافتنی مشتری بابت برگشت {return_no}", 0, total_net, int(header["party_id"])),
                ],
            )
        else:
            journal = JournalInput(
                doc_date=return_input.return_date.strip(),
                description=f"ثبت برگشت از خرید شماره {return_no} بابت فاکتور {header['invoice_no']}",
                source_type="purchase_return",
                source_id=return_id,
                lines=[
                    JournalLineInput(PURCHASE_AP_ACCOUNT, f"کاهش حساب پرداختنی فروشنده بابت برگشت {return_no}", total_net, 0, int(header["party_id"])),
                    JournalLineInput(INVENTORY_ACCOUNT, f"کاهش موجودی کالا بابت برگشت از خرید {return_no}", 0, total_net, int(header["party_id"])),
                ],
            )

        journal_id = create_journal(journal, status="posted", conn_override=conn)
        conn.execute("UPDATE return_headers SET journal_header_id = ? WHERE id = ?", (journal_id, return_id))

        conn.commit()
        log_action("create", return_input.return_type, return_id, {"total_net": total_net, "original_invoice_id": return_input.original_invoice_id})
        return return_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
