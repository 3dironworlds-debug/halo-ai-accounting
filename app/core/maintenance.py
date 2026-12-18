from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

import csv
from html import escape
import shutil
from openpyxl import Workbook
from datetime import datetime
from pathlib import Path

from app.config import DB_PATH, DATA_DIR
from app.accounting.journal import trial_balance, account_ledger
from app.accounting.inventory import inventory_balance
from app.accounting.cashbank import cash_bank_balance
from app.accounting.checks import list_checks
from app.accounting.invoices import get_invoice_details
from app.core.audit import log_action
from app.core.security import require_permission


def ensure_exports_dir() -> Path:
    out = DATA_DIR / "exports"
    out.mkdir(parents=True, exist_ok=True)
    return out


def ensure_backups_dir() -> Path:
    out = DATA_DIR / "backups"
    out.mkdir(parents=True, exist_ok=True)
    return out


def write_csv(filename: str, rows: list[dict]) -> Path:
    out_dir = ensure_exports_dir()
    path = out_dir / filename

    fieldnames: list[str] = []
    for row in rows:
        for key in row.keys():
            if key not in fieldnames:
                fieldnames.append(key)

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    return path


def export_trial_balance_csv() -> Path:
    return write_csv("trial_balance.csv", trial_balance())


def export_ledger_csv() -> Path:
    return write_csv("ledger.csv", account_ledger())


def export_inventory_csv() -> Path:
    return write_csv("inventory_balance.csv", inventory_balance())


def export_cash_bank_csv() -> Path:
    return write_csv("cash_bank_balance.csv", cash_bank_balance())


def export_checks_csv() -> Path:
    return write_csv("checks.csv", list_checks("all", 10000))


def create_database_backup() -> Path:
    require_permission("backup")
    out_dir = ensure_backups_dir()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = out_dir / f"accounting_backup_{stamp}.db"
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")
    shutil.copy2(DB_PATH, backup_path)
    log_action("backup", "database", None, {"file": str(backup_path)})
    return backup_path


def restore_database_backup(backup_path: str | Path) -> Path:
    require_permission("restore")
    source = Path(backup_path)
    if not source.exists():
        raise FileNotFoundError(f"Backup file not found: {source}")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        safety = ensure_backups_dir() / f"before_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        shutil.copy2(DB_PATH, safety)

    shutil.copy2(source, DB_PATH)
    log_action("restore", "database", None, {"file": str(source)})
    return DB_PATH


def ensure_prints_dir() -> Path:
    out = DATA_DIR / "prints"
    out.mkdir(parents=True, exist_ok=True)
    return out


def write_excel(filename: str, rows: list[dict], sheet_name: str = "Report") -> Path:
    require_permission("export")
    out_dir = ensure_exports_dir()
    path = out_dir / filename

    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name[:31]

    fieldnames: list[str] = []
    for row in rows:
        for key in row.keys():
            if key not in fieldnames:
                fieldnames.append(key)

    if not fieldnames:
        fieldnames = ["empty"]

    ws.append(fieldnames)
    for row in rows:
        ws.append([row.get(key, "") for key in fieldnames])

    for col in ws.columns:
        max_len = 10
        letter = col[0].column_letter
        for cell in col:
            max_len = max(max_len, len(str(cell.value or "")))
        ws.column_dimensions[letter].width = min(max_len + 2, 45)

    wb.save(path)
    log_action("export_excel", "report", None, {"file": str(path)})
    return path


def export_trial_balance_excel() -> Path:
    return write_excel("trial_balance.xlsx", trial_balance(), "Trial Balance")


def export_ledger_excel() -> Path:
    return write_excel("ledger.xlsx", account_ledger(), "Ledger")


def export_inventory_excel() -> Path:
    return write_excel("inventory_balance.xlsx", inventory_balance(), "Inventory")


def export_cash_bank_excel() -> Path:
    return write_excel("cash_bank_balance.xlsx", cash_bank_balance(), "CashBank")


def export_checks_excel() -> Path:
    return write_excel("checks.xlsx", list_checks("all", 10000), "Checks")


def create_invoice_print_html(invoice_id: int) -> Path:
    data = get_invoice_details(int(invoice_id))
    h = data["header"]
    lines = data["lines"]

    out_dir = ensure_prints_dir()
    filename = f"invoice_{h['invoice_type']}_{h['invoice_no']}.html"
    path = out_dir / filename

    rows_html = ""
    for line in lines:
        rows_html += f"""
        <tr>
            <td>{line['line_no']}</td>
            <td>{escape(str(line['product_code']))}</td>
            <td>{escape(str(line['product_title']))}</td>
            <td>{line['quantity']}</td>
            <td>{escape(str(line['unit']))}</td>
            <td>{line['unit_price']:,.2f}</td>
            <td>{line['discount']:,.2f}</td>
            <td>{line['net_amount']:,.2f}</td>
        </tr>
        """

    invoice_title = tr('فاکتور فروش') if h["invoice_type"] == "sales" else tr('فاکتور خرید')

    html = ''.join([tr('<!doctype html>\n<html lang="fa" dir="rtl">\n<head>\n<meta charset="utf-8">\n<title>'), f'{invoice_title}', ' ', f"{h['invoice_no']}", tr('</title>\n<style>\nbody {\n    font-family: Tahoma, Arial, sans-serif;\n    direction: rtl;\n    margin: 32px;\n    color: #111827;\n}\n.header {\n    display: flex;\n    justify-content: space-between;\n    border-bottom: 2px solid #111827;\n    padding-bottom: 12px;\n    margin-bottom: 20px;\n}\nh1 { margin: 0; font-size: 24px; }\n.info {\n    display: grid;\n    grid-template-columns: 1fr 1fr;\n    gap: 8px 24px;\n    margin-bottom: 20px;\n}\ntable {\n    width: 100%;\n    border-collapse: collapse;\n    margin-top: 16px;\n}\nth, td {\n    border: 1px solid #9CA3AF;\n    padding: 8px;\n    text-align: center;\n}\nth { background: #E5E7EB; }\n.total {\n    margin-top: 20px;\n    width: 360px;\n    margin-right: auto;\n}\n@media print {\n    button { display: none; }\n    body { margin: 12mm; }\n}\n</style>\n</head>\n<body>\n<button onclick="window.print()">چاپ</button>\n<div class="header">\n    <h1>'), f'{invoice_title}', tr('</h1>\n    <div>شماره: '), f"{h['invoice_no']}", tr('</div>\n</div>\n\n<div class="info">\n    <div><b>تاریخ:</b> '), f"{escape(str(h['invoice_date']))}", tr('</div>\n    <div><b>طرف حساب:</b> '), f"{escape(str(h['party_code']))}", ' - ', f"{escape(str(h['party_name']))}", tr('</div>\n    <div><b>انبار:</b> '), f"{escape(str(h.get('warehouse_title') or '-'))}", tr('</div>\n    <div><b>شماره سند حسابداری:</b> '), f"{h.get('journal_doc_no') or '-'}", tr('</div>\n    <div><b>شرح:</b> '), f"{escape(str(h.get('description') or ''))}", tr('</div>\n</div>\n\n<table>\n<thead>\n<tr>\n    <th>ردیف</th>\n    <th>کد</th>\n    <th>شرح کالا/خدمت</th>\n    <th>تعداد</th>\n    <th>واحد</th>\n    <th>قیمت واحد</th>\n    <th>تخفیف</th>\n    <th>مبلغ خالص</th>\n</tr>\n</thead>\n<tbody>\n'), f'{rows_html}', tr('\n</tbody>\n</table>\n\n<table class="total">\n<tr><th>جمع ناخالص</th><td>'), f"{h['total_gross']:,.2f}", tr('</td></tr>\n<tr><th>جمع تخفیف</th><td>'), f"{h['total_discount']:,.2f}", tr('</td></tr>\n<tr><th>جمع خالص</th><td>'), f"{h['total_net']:,.2f}", '</td></tr>\n</table>\n</body>\n</html>\n'])
    path.write_text(html, encoding="utf-8")
    log_action("print_html", h["invoice_type"], int(invoice_id), {"file": str(path)})
    return path
