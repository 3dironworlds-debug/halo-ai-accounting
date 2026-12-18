from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from app.db import connect
from app.accounting.journal import JournalInput, JournalLineInput, create_journal
from app.core.security import require_permission
from app.core.audit import log_action
from app.accounting.inventory_controls import validate_sales_stock_availability

SALES_AR_ACCOUNT = "1200"
SALES_REVENUE_ACCOUNT = "4100"
PURCHASE_AP_ACCOUNT = "2100"
INVENTORY_ACCOUNT = "1300"
EXPENSE_PURCHASE_ACCOUNT = "5300"

@dataclass(frozen=True)
class InvoiceLineInput:
    product_id: int
    description: str
    quantity: float
    unit_price: float
    discount: float = 0

@dataclass(frozen=True)
class InvoiceInput:
    invoice_date: str
    party_id: int
    warehouse_id: Optional[int]
    description: str
    lines: list[InvoiceLineInput]

def calculate_line(line: InvoiceLineInput) -> dict:
    gross = float(line.quantity) * float(line.unit_price)
    discount = float(line.discount or 0)
    return {"gross_amount": round(gross, 2), "discount": round(discount, 2), "net_amount": round(gross - discount, 2)}

def validate_invoice(invoice: InvoiceInput, invoice_type: str) -> list[str]:
    errors = []
    if invoice_type not in {"sales", "purchase"}:
        errors.append("نوع فاکتور معتبر نیست.")
    if not invoice.invoice_date.strip():
        errors.append("تاریخ فاکتور خالی است.")
    if not invoice.party_id:
        errors.append("شخص انتخاب نشده است.")
    if not invoice.lines:
        errors.append("فاکتور باید حداقل یک ردیف داشته باشد.")
    total = 0.0
    conn = connect()
    try:
        for index, line in enumerate(invoice.lines, start=1):
            if line.quantity <= 0:
                errors.append(f"ردیف {index}: تعداد باید بزرگ‌تر از صفر باشد.")
            if line.unit_price < 0:
                errors.append(f"ردیف {index}: قیمت واحد منفی مجاز نیست.")
            calc = calculate_line(line)
            if calc["net_amount"] < 0:
                errors.append(f"ردیف {index}: تخفیف بیشتر از مبلغ ناخالص است.")
            total += calc["net_amount"]
            product = conn.execute("SELECT * FROM products WHERE id = ?", (line.product_id,)).fetchone()
            if product is None:
                errors.append(f"ردیف {index}: کالا/خدمت پیدا نشد.")
            elif product["stock_tracking"] and not invoice.warehouse_id:
                errors.append(f"ردیف {index}: برای کالای موجودی‌دار، انبار باید انتخاب شود.")
        if invoice_type == "sales":
            errors.extend(validate_sales_stock_availability(invoice.warehouse_id, invoice.lines))
        if total <= 0:
            errors.append("جمع خالص فاکتور باید بزرگ‌تر از صفر باشد.")
    finally:
        conn.close()
    return errors

def create_invoice(invoice: InvoiceInput, invoice_type: str, post_journal: bool = True) -> int:
    require_permission("create_invoice")
    errors = validate_invoice(invoice, invoice_type)
    if errors:
        raise ValueError("\n".join(errors))
    conn = connect()
    try:
        invoice_no = int(conn.execute(
            "SELECT COALESCE(MAX(invoice_no), 0) + 1 AS n FROM invoice_headers WHERE invoice_type = ?",
            (invoice_type,)
        ).fetchone()["n"])
        totals = [calculate_line(line) for line in invoice.lines]
        total_gross = round(sum(t["gross_amount"] for t in totals), 2)
        total_discount = round(sum(t["discount"] for t in totals), 2)
        total_net = round(sum(t["net_amount"] for t in totals), 2)
        cur = conn.execute("""
            INSERT INTO invoice_headers(invoice_no, invoice_type, invoice_date, party_id, warehouse_id,
                                        description, status, total_gross, total_discount, total_net)
            VALUES (?, ?, ?, ?, ?, ?, 'posted', ?, ?, ?)
        """, (invoice_no, invoice_type, invoice.invoice_date.strip(), int(invoice.party_id), invoice.warehouse_id,
              invoice.description.strip(), total_gross, total_discount, total_net))
        invoice_id = int(cur.lastrowid)

        for line_no, line in enumerate(invoice.lines, start=1):
            calc = calculate_line(line)
            conn.execute("""
                INSERT INTO invoice_lines(header_id, line_no, product_id, description, quantity, unit_price,
                                          discount, gross_amount, net_amount)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (invoice_id, line_no, int(line.product_id), line.description.strip(),
                  float(line.quantity), float(line.unit_price), float(line.discount or 0),
                  calc["gross_amount"], calc["net_amount"]))
            product = conn.execute("SELECT * FROM products WHERE id = ?", (int(line.product_id),)).fetchone()
            if product and product["stock_tracking"] and invoice.warehouse_id:
                if invoice_type == "sales":
                    conn.execute("""
                        INSERT INTO inventory_movements(movement_date, warehouse_id, product_id, source_type, source_id,
                                                        quantity_in, quantity_out, unit_cost, description)
                        VALUES (?, ?, ?, 'sales_invoice', ?, 0, ?, ?, ?)
                    """, (invoice.invoice_date.strip(), int(invoice.warehouse_id), int(line.product_id), invoice_id,
                          float(line.quantity), float(product["purchase_price"] or 0), f"خروج بابت فاکتور فروش {invoice_no}"))
                else:
                    conn.execute("""
                        INSERT INTO inventory_movements(movement_date, warehouse_id, product_id, source_type, source_id,
                                                        quantity_in, quantity_out, unit_cost, description)
                        VALUES (?, ?, ?, 'purchase_invoice', ?, ?, 0, ?, ?)
                    """, (invoice.invoice_date.strip(), int(invoice.warehouse_id), int(line.product_id), invoice_id,
                          float(line.quantity), float(line.unit_price), f"ورود بابت فاکتور خرید {invoice_no}"))

        journal_id = None
        if post_journal:
            if invoice_type == "sales":
                j = JournalInput(
                    doc_date=invoice.invoice_date,
                    description=f"ثبت فروش فاکتور شماره {invoice_no}",
                    source_type="sales_invoice",
                    source_id=invoice_id,
                    lines=[
                        JournalLineInput(SALES_AR_ACCOUNT, f"بدهکار شدن مشتری بابت فاکتور فروش {invoice_no}", total_net, 0, invoice.party_id),
                        JournalLineInput(SALES_REVENUE_ACCOUNT, f"درآمد فروش بابت فاکتور {invoice_no}", 0, total_net, invoice.party_id),
                    ],
                )
            else:
                j = JournalInput(
                    doc_date=invoice.invoice_date,
                    description=f"ثبت خرید فاکتور شماره {invoice_no}",
                    source_type="purchase_invoice",
                    source_id=invoice_id,
                    lines=[
                        JournalLineInput(INVENTORY_ACCOUNT, f"خرید کالا/خدمت بابت فاکتور خرید {invoice_no}", total_net, 0, invoice.party_id),
                        JournalLineInput(PURCHASE_AP_ACCOUNT, f"بستانکار شدن فروشنده بابت فاکتور خرید {invoice_no}", 0, total_net, invoice.party_id),
                    ],
                )
            journal_id = create_journal(j, status="posted", conn_override=conn)
            conn.execute("UPDATE invoice_headers SET journal_header_id = ? WHERE id = ?", (journal_id, invoice_id))
        conn.commit()
        log_action("create", invoice_type, invoice_id, {"total_net": total_net})
        return invoice_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def create_sales_invoice(invoice: InvoiceInput) -> int:
    return create_invoice(invoice, "sales", True)

def create_purchase_invoice(invoice: InvoiceInput) -> int:
    return create_invoice(invoice, "purchase", True)

def list_invoices(invoice_type: str, limit: int = 100) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute("""
            SELECT h.*, p.code AS party_code, p.name AS party_name, w.title AS warehouse_title, j.doc_no AS journal_doc_no
            FROM invoice_headers h
            JOIN parties p ON p.id = h.party_id
            LEFT JOIN warehouses w ON w.id = h.warehouse_id
            LEFT JOIN journal_headers j ON j.id = h.journal_header_id
            WHERE h.invoice_type = ?
            ORDER BY h.invoice_no DESC
            LIMIT ?
        """, (invoice_type, limit)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def get_invoice_details(invoice_id: int) -> dict:
    conn = connect()
    try:
        header = conn.execute("""
            SELECT h.*, p.code AS party_code, p.name AS party_name, w.title AS warehouse_title, j.doc_no AS journal_doc_no
            FROM invoice_headers h
            JOIN parties p ON p.id = h.party_id
            LEFT JOIN warehouses w ON w.id = h.warehouse_id
            LEFT JOIN journal_headers j ON j.id = h.journal_header_id
            WHERE h.id = ?
        """, (invoice_id,)).fetchone()
        if header is None:
            raise ValueError("فاکتور پیدا نشد.")
        lines = conn.execute("""
            SELECT l.*, pr.code AS product_code, pr.title AS product_title, pr.item_type, pr.unit
            FROM invoice_lines l
            JOIN products pr ON pr.id = l.product_id
            WHERE l.header_id = ?
            ORDER BY l.line_no
        """, (invoice_id,)).fetchall()
        return {"header": dict(header), "lines": [dict(r) for r in lines]}
    finally:
        conn.close()
