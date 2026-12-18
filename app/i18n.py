"""Presentation-only localization; never translate record IDs or user-entered data."""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path
from app.config import DATA_DIR

CATALOG = json.loads((Path(__file__).parent / 'translations' / 'en.json').read_text(encoding='utf-8'))
LANG_PATH = DATA_DIR / 'language.json'


def preferred_language() -> str:
    try:
        lang = json.loads(LANG_PATH.read_text(encoding='utf-8')).get('language')
        return lang if lang in ('fa', 'en') else 'en'
    except (OSError, ValueError, AttributeError):
        return 'en'


def _resolve_language() -> str:
    for i, arg in enumerate(sys.argv):
        if arg == '--lang' and i + 1 < len(sys.argv) and sys.argv[i + 1] in ('fa', 'en'):
            return sys.argv[i + 1]
    lang = os.getenv('HALO_LANGUAGE')
    return lang if lang in ('fa', 'en') else preferred_language()


_ACTIVE_LANGUAGE = _resolve_language()

def get_language() -> str:
    return _ACTIVE_LANGUAGE

def save_language(lang: str) -> None:
    if lang not in ('fa', 'en'):
        raise ValueError('Unsupported language')
    LANG_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp = LANG_PATH.with_suffix('.tmp')
    temp.write_text(json.dumps({'language': lang}), encoding='utf-8')
    temp.replace(LANG_PATH)


def tr(text: str) -> str:
    return CATALOG.get(text, text) if get_language() == 'en' else text


def tr_message(message: object) -> str:
    """Translate known diagnostic fragments; preserve unknown diagnostic details."""
    text = str(message)
    if get_language() != 'en':
        return text
    if text in CATALOG:
        return CATALOG[text]
    # Match complete or long diagnostic fragments, not isolated words within data.
    for source in _DIAGNOSTICS:
        text = text.replace(source, CATALOG[source])
    return text


_DIAGNOSTICS = sorted((key for key in CATALOG if (len(key.strip()) >= 8 or key in ('ردیف ', ' بستانکار=', ' پیدا نشد.')) and '<' not in key and '\n' not in key), key=len, reverse=True)


def layout_direction():
    from PySide6.QtCore import Qt
    return Qt.RightToLeft if get_language() == 'fa' else Qt.LeftToRight


# Stable business codes are translated only for display, never for storage.
_CODE_LABELS = {
    "asset": ("دارایی", "Asset"), "liability": ("بدهی", "Liability"),
    "equity": ("حقوق مالکانه", "Equity"), "revenue": ("درآمد", "Revenue"),
    "expense": ("هزینه", "Expense"), "customer": ("مشتری", "Customer"),
    "vendor": ("فروشنده", "Vendor"), "employee": ("کارمند", "Employee"),
    "general": ("عمومی", "General"), "goods": ("کالا", "Goods"),
    "service": ("خدمت", "Service"), "admin": ("مدیر", "Administrator"),
    "accountant": ("حسابدار", "Accountant"), "cashier": ("صندوقدار", "Cashier"),
    "viewer": ("مشاهده‌گر", "Viewer"), "received": ("دریافتی", "Received"),
    "paid": ("پرداخت‌شده", "Paid"), "pending": ("در انتظار", "Pending"),
    "collected": ("وصول‌شده", "Collected"), "bounced": ("برگشتی", "Bounced"),
    "cancelled": ("باطل‌شده", "Cancelled"),
    "receipt_customer": ("دریافت از مشتری", "Customer receipt"),
    "payment_vendor": ("پرداخت به فروشنده", "Vendor payment"),
    "payment_expense": ("پرداخت هزینه", "Expense payment"),
}

def code_label(code: str) -> str:
    return _CODE_LABELS.get(code, (code, code))[get_language() == "en"]

def populate_code_combo(combo, codes):
    for code in codes:
        combo.addItem(code_label(code), code)


# Exact built-in identifier and original label pairs only.
_DEFAULT_LABELS = {('account', '1000', 'دارایی\u200cها'): 'Assets', ('account', '1100', 'صندوق و بانک'): 'Cash and Bank', ('account', '1110', 'صندوق'): 'Cash', ('account', '1120', 'بانک'): 'Bank', ('account', '1200', 'حساب\u200cهای دریافتنی'): 'Accounts Receivable', ('account', '1300', 'موجودی کالا'): 'Inventory', ('account', '2000', 'بدهی\u200cها'): 'Liabilities', ('account', '2100', 'حساب\u200cهای پرداختنی'): 'Accounts Payable', ('account', '2200', 'اسناد پرداختنی'): 'Notes Payable', ('account', '3000', 'حقوق صاحبان سرمایه'): 'Equity', ('account', '3100', 'سرمایه'): 'Capital', ('account', '4000', 'درآمدها'): 'Revenue', ('account', '4100', 'فروش کالا و خدمات'): 'Sales of Goods and Services', ('account', '5000', 'هزینه\u200cها'): 'Expenses', ('account', '5100', 'هزینه عمومی و اداری'): 'General and Administrative Expenses', ('account', '5200', 'هزینه حقوق و دستمزد'): 'Payroll Expenses', ('account', '5300', 'بهای تمام شده کالای فروش رفته'): 'Cost of Goods Sold', ('party', 'CUST-001', 'مشتری نمونه'): 'Demo Customer', ('warehouse', 'MAIN', 'انبار اصلی'): 'Main Warehouse', ('cashbank', 'BANK-001', 'بانک اصلی'): 'Main Bank', ('user', 'admin', 'مدیر سیستم'): 'System Administrator'}

def default_label(kind: str, code: str, value: str) -> str:
    return _DEFAULT_LABELS.get((kind, code, value), value) if get_language() == "en" else value
