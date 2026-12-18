from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

QUICK_PAGE_CATALOG: dict[str, dict[str, str]] = {
    "dashboard": {"title": tr('داشبورد'), "group": tr('عمومی')},
    "pos": {"title": tr('فروش سریع / POS'), "group": tr('فروش و صندوق')},
    "sales_invoice": {"title": tr('فاکتور فروش'), "group": tr('فروش و صندوق')},
    "returns": {"title": tr('برگشت فروش/خرید'), "group": tr('فروش و صندوق')},
    "purchase_invoice": {"title": tr('فاکتور خرید'), "group": tr('فروش و صندوق')},
    "pos_shift": {"title": tr('شیفت صندوق'), "group": tr('فروش و صندوق')},
    "daily_pos_sales": {"title": tr('فروش روزانه POS'), "group": tr('فروش و صندوق')},

    "products": {"title": tr('کالا و خدمات'), "group": tr('کالا و انبار')},
    "inventory": {"title": tr('انبار و موجودی'), "group": tr('کالا و انبار')},
    "inventory_value": {"title": tr('ارزش موجودی'), "group": tr('کالا و انبار')},
    "stock_alerts": {"title": tr('هشدار موجودی'), "group": tr('کالا و انبار')},
    "product_profit": {"title": tr('سود کالا'), "group": tr('کالا و انبار')},

    "parties": {"title": tr('اشخاص'), "group": tr('اشخاص')},
    "party_balances": {"title": tr('مانده اشخاص'), "group": tr('اشخاص')},
    "party_ledger": {"title": tr('دفتر تفصیلی اشخاص'), "group": tr('اشخاص')},
    "sales_by_party": {"title": tr('فروش بر اساس مشتری'), "group": tr('اشخاص')},

    "cashbank_ops": {"title": tr('دریافت و پرداخت'), "group": tr('مالی')},
    "checks": {"title": tr('چک\u200cها'), "group": tr('مالی')},
    "cashbank_report": {"title": tr('صندوق و بانک'), "group": tr('مالی')},
    "due_checks": {"title": tr('سررسید چک\u200cها'), "group": tr('مالی')},

    "accounts": {"title": tr('کدینگ حساب\u200cها'), "group": tr('حسابداری')},
    "journal": {"title": tr('اسناد حسابداری'), "group": tr('حسابداری')},
    "reports": {"title": tr('گزارش\u200cها'), "group": tr('حسابداری')},
    "report_center": {"title": tr('مرکز گزارش\u200cها'), "group": tr('حسابداری')},
    "cancellation": {"title": tr('ابطال عملیات'), "group": tr('حسابداری')},
    "opening_balances": {"title": tr('اطلاعات اول دوره'), "group": tr('حسابداری')},
    "balance_sheet": {"title": tr('ترازنامه'), "group": tr('حسابداری')},
    "receivables_payables": {"title": tr('دریافتنی / پرداختنی'), "group": tr('حسابداری')},
    "account_review": {"title": tr('مرور حساب\u200cها'), "group": tr('حسابداری')},

    "management": {"title": tr('مدیریت کاربران و لاگ'), "group": tr('سیستم')},
    "maintenance": {"title": tr('نگهداری / بکاپ'), "group": tr('سیستم')},
    "system_tools": {"title": tr('ابزارهای سیستم'), "group": tr('سیستم')},
    "settings": {"title": tr('تنظیمات'), "group": tr('سیستم')},
    "license": {"title": tr('لایسنس'), "group": tr('سیستم')},
    "product_roadmap": {"title": tr('نقشه محصول تجاری'), "group": tr('سیستم')},
}

DEFAULT_PINNED_QUICK_PAGES = ["pos", "sales_invoice", "cashbank_ops", "stock_alerts", "party_balances"]

QUICK_GROUPS: list[tuple[str, list[str]]] = [
    (tr('فروش'), ["pos", "sales_invoice", "returns", "purchase_invoice", "pos_shift", "daily_pos_sales"]),
    (tr('کالا/انبار'), ["products", "inventory", "inventory_value", "stock_alerts", "product_profit"]),
    (tr('اشخاص'), ["parties", "party_balances", "party_ledger", "sales_by_party"]),
    (tr('مالی'), ["cashbank_ops", "checks", "cashbank_report", "due_checks"]),
    (tr('حسابداری'), ["opening_balances", "balance_sheet", "receivables_payables", "account_review", "accounts", "journal", "reports", "report_center", "cancellation"]),
    (tr('سیستم'), ["management", "maintenance", "system_tools", "settings", "license", "product_roadmap"]),
]


def page_title(page_key: str) -> str:
    return QUICK_PAGE_CATALOG.get(page_key, {}).get("title", page_key)


def page_group(page_key: str) -> str:
    return QUICK_PAGE_CATALOG.get(page_key, {}).get("group", "-")


def normalize_quick_pins(keys: list[str] | None) -> list[str]:
    result: list[str] = []
    for key in keys or []:
        if key in QUICK_PAGE_CATALOG and key not in result:
            result.append(key)
    return result


def available_quick_pages() -> list[tuple[str, str, str]]:
    rows = []
    for key, data in QUICK_PAGE_CATALOG.items():
        rows.append((key, data["title"], data["group"]))
    rows.sort(key=lambda r: (r[2], r[1]))
    return rows
