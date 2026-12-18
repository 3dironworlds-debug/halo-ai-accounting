from __future__ import annotations
from html import escape
from app.i18n import tr, tr_message, layout_direction

from dataclasses import dataclass
from pathlib import Path
from datetime import datetime

from app.config import DATA_DIR
from app.accounting.invoices import InvoiceInput, InvoiceLineInput, create_sales_invoice, get_invoice_details
from app.accounting.cashbank import RPInput, create_receipt_payment
from app.core.maintenance import ensure_prints_dir
from app.core.audit import log_action


@dataclass(frozen=True)
class POSLineInput:
    product_id: int
    description: str
    quantity: float
    unit_price: float
    discount: float = 0


@dataclass(frozen=True)
class POSInput:
    sale_date: str
    party_id: int
    warehouse_id: int
    cash_bank_id: int | None
    description: str
    received_amount: float
    lines: list[POSLineInput]


def calculate_pos_totals(lines: list[POSLineInput]) -> dict:
    gross = 0.0
    discount = 0.0
    net = 0.0
    for line in lines:
        line_gross = float(line.quantity) * float(line.unit_price)
        line_discount = float(line.discount or 0)
        gross += line_gross
        discount += line_discount
        net += line_gross - line_discount
    return {
        "gross": round(gross, 2),
        "discount": round(discount, 2),
        "net": round(net, 2),
    }


def create_pos_sale(pos: POSInput) -> dict:
    if not pos.party_id:
        raise ValueError("برای فروش سریع، مشتری باید انتخاب شود.")
    if not pos.warehouse_id:
        raise ValueError("برای فروش سریع، انبار باید انتخاب شود.")
    if not pos.lines:
        raise ValueError("فروش باید حداقل یک ردیف داشته باشد.")

    invoice_lines = [
        InvoiceLineInput(
            product_id=line.product_id,
            description=line.description,
            quantity=float(line.quantity),
            unit_price=float(line.unit_price),
            discount=float(line.discount or 0),
        )
        for line in pos.lines
    ]

    totals = calculate_pos_totals(pos.lines)
    invoice_id = create_sales_invoice(
        InvoiceInput(
            invoice_date=pos.sale_date,
            party_id=int(pos.party_id),
            warehouse_id=int(pos.warehouse_id),
            description=pos.description or "فروش سریع POS",
            lines=invoice_lines,
        )
    )

    rp_id = None
    paid_amount = min(float(pos.received_amount or 0), float(totals["net"]))
    if paid_amount > 0:
        if not pos.cash_bank_id:
            raise ValueError("برای ثبت دریافت وجه، صندوق/بانک باید انتخاب شود.")
        rp_id = create_receipt_payment(
            RPInput(
                rp_type="receipt_customer",
                rp_date=pos.sale_date,
                party_id=int(pos.party_id),
                cash_bank_id=int(pos.cash_bank_id),
                amount=paid_amount,
                description=f"دریافت وجه فروش سریع برای فاکتور داخلی {invoice_id}",
            )
        )

    receipt_path = create_pos_receipt_html(invoice_id, received_amount=float(pos.received_amount or 0))
    log_action("create", "pos_sale", invoice_id, {"invoice_id": invoice_id, "receipt_payment_id": rp_id})
    return {
        "invoice_id": invoice_id,
        "receipt_payment_id": rp_id,
        "receipt_path": str(receipt_path),
        "total_net": totals["net"],
        "paid_amount": paid_amount,
        "change_amount": max(0.0, float(pos.received_amount or 0) - float(totals["net"])),
        "remaining_amount": max(0.0, float(totals["net"]) - paid_amount),
    }


def create_pos_receipt_html(invoice_id: int, received_amount: float = 0) -> Path:
    data = get_invoice_details(int(invoice_id))
    h = data["header"]
    lines = data["lines"]

    out_dir = ensure_prints_dir()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out_dir / f"pos_receipt_{h['invoice_no']}_{stamp}.html"

    rows_html = ""
    for line in lines:
        rows_html += f"""
        <tr>
            <td>{line['line_no']}</td>
            <td>{escape(str(line['product_title']))}</td>
            <td>{line['quantity']}</td>
            <td>{line['unit_price']:,.2f}</td>
            <td>{line['net_amount']:,.2f}</td>
        </tr>
        """

    total_net = float(h["total_net"] or 0)
    change = max(0.0, float(received_amount or 0) - total_net)
    remaining = max(0.0, total_net - float(received_amount or 0))

    html = ''.join([tr('<!doctype html>\n<html lang="fa" dir="rtl">\n<head>\n<meta charset="utf-8">\n<title>فیش فروش '), f"{h['invoice_no']}", tr('</title>\n<style>\nbody {\n    font-family: Tahoma, Arial, sans-serif;\n    direction: rtl;\n    width: 80mm;\n    margin: 0 auto;\n    padding: 8px;\n    color: #111;\n}\nh1 {\n    font-size: 16px;\n    text-align: center;\n    margin: 4px 0;\n}\n.meta {\n    font-size: 11px;\n    border-top: 1px dashed #333;\n    border-bottom: 1px dashed #333;\n    padding: 6px 0;\n    margin: 6px 0;\n}\ntable {\n    width: 100%;\n    border-collapse: collapse;\n    font-size: 10px;\n}\nth, td {\n    border-bottom: 1px dotted #999;\n    padding: 4px 2px;\n    text-align: center;\n}\n.totals {\n    font-size: 12px;\n    margin-top: 8px;\n    border-top: 1px dashed #333;\n    padding-top: 6px;\n}\n.footer {\n    text-align: center;\n    font-size: 10px;\n    margin-top: 10px;\n}\n@media print {\n    body { width: 80mm; }\n}\n</style>\n</head>\n<body>\n<h1>Halo AI Accounting</h1>\n<div class="meta">\n<div>شماره فاکتور: '), f"{h['invoice_no']}", tr('</div>\n<div>تاریخ: '), f"{escape(str(h['invoice_date']))}", tr('</div>\n<div>مشتری: '), f"{escape(str(h['party_name']))}", tr('</div>\n</div>\n<table>\n<thead>\n<tr>\n<th>#</th>\n<th>کالا</th>\n<th>تعداد</th>\n<th>قیمت</th>\n<th>مبلغ</th>\n</tr>\n</thead>\n<tbody>\n'), f'{rows_html}', tr('\n</tbody>\n</table>\n<div class="totals">\n<div>جمع ناخالص: '), f"{float(h['total_gross'] or 0):,.2f}", tr('</div>\n<div>تخفیف: '), f"{float(h['total_discount'] or 0):,.2f}", tr('</div>\n<div><strong>قابل پرداخت: '), f'{total_net:,.2f}', tr('</strong></div>\n<div>دریافتی: '), f'{float(received_amount or 0):,.2f}', tr('</div>\n<div>باقی\u200cمانده: '), f'{remaining:,.2f}', tr('</div>\n<div>برگشتی: '), f'{change:,.2f}', tr('</div>\n</div>\n<div class="footer">\nاز خرید شما سپاسگزاریم\n</div>\n<script>\nwindow.onload = function() {\n    // Uncomment for automatic print:\n    // window.print();\n};\n</script>\n</body>\n</html>')])
    path.write_text(html, encoding="utf-8")
    return path
