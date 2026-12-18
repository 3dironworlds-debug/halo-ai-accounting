from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction, get_language, default_label, code_label
from app.ui.language_switch import request_language_change

import sys
from dataclasses import dataclass

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
    QLabel, QStackedWidget, QStatusBar, QPushButton, QSizePolicy, QToolButton, QMenu
)
from PySide6.QtCore import Qt, QLocale, QTranslator, QLibraryInfo

from app.config import APP_NAME, load_settings
from app.db import initialize_database
from app.accounting.journal import create_demo_journal_if_empty
from app.core.security import get_user, ensure_user_passwords
from app.core.license_manager import license_summary
from app.core.quick_menu import QUICK_GROUPS, QUICK_PAGE_CATALOG, page_title, normalize_quick_pins
from app.ui.theme import DARK_STYLE

from app.ui.modern_dashboard_page import ModernDashboardPage
from app.ui.accounts_page import AccountsPage
from app.ui.parties_page import PartiesPage
from app.ui.products_page import ProductsPage
from app.ui.invoice_page import InvoicePage
from app.ui.cashbank_page import CashBankPage
from app.ui.checks_page import ChecksPage
from app.ui.simple_table_pages import InventoryPage, CashBankReportPage, ReportsPage
from app.ui.journal_page import JournalPage
from app.ui.management_page import ManagementPage
from app.ui.maintenance_page import MaintenancePage
from app.ui.settings_page import SettingsPage
from app.ui.license_page import LicensePage
from app.ui.product_roadmap_page import ProductRoadmapPage
from app.ui.business_reports_page import PartyBalancesPage, PartyLedgerPage, DueChecksPage, ProductProfitPage, SalesByPartyPage
from app.ui.cancellation_page import CancellationPage
from app.ui.inventory_value_page import InventoryValuePage
from app.ui.stock_alerts_page import StockAlertsPage
from app.ui.pos_page import POSPage
from app.ui.pos_shift_page import POSShiftPage
from app.ui.daily_pos_sales_page import DailyPOSSalesPage
from app.ui.system_tools_page import SystemToolsPage
from app.ui.report_center_page import ReportCenterPage
from app.ui.quick_menu_settings_page import QuickMenuSettingsPage
from app.ui.opening_balances_page import OpeningBalancesPage
from app.ui.financial_statement_pages import BalanceSheetPage, ReceivablesPayablesPage, AccountReviewPage
from app.ui.returns_page import ReturnsPage
from app.ui.login_dialog import LoginDialog


@dataclass(frozen=True)
class PageDef:
    key: str
    title: str
    widget: QWidget


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = load_settings()

        self.setWindowTitle(f"{APP_NAME} - {self.settings.company_name}")
        self.resize(1500, 900)
        self.setMinimumSize(1150, 720)
        self.setLayoutDirection(layout_direction())

        self.pages: dict[str, int] = {}
        self.page_titles: dict[str, str] = {}

        self.stack = QStackedWidget()
        self.page_header = QLabel(tr('داشبورد مدیریتی'))
        self.page_header.setObjectName("pageTitle")

        self.create_menu_bar()

        root = QWidget()
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self.build_top_bar())
        root_layout.addWidget(self.build_quick_bar())

        content_outer = QWidget()
        content_layout = QVBoxLayout(content_outer)
        content_layout.setContentsMargins(16, 16, 16, 16)
        content_layout.setSpacing(10)

        content_panel = QFrame()
        content_panel.setObjectName("contentPanel")
        content_panel.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        panel_layout = QVBoxLayout(content_panel)
        panel_layout.setContentsMargins(16, 16, 16, 16)
        panel_layout.setSpacing(12)
        panel_layout.addWidget(self.page_header)
        panel_layout.addWidget(self.stack, 1)

        content_layout.addWidget(content_panel, 1)
        root_layout.addWidget(content_outer, 1)

        self.setCentralWidget(root)

        self.register_pages()

        status = QStatusBar()
        status.addPermanentWidget(QLabel(tr('مرحله ۳۰ | برگشت فروش | برگشت خرید | سند خودکار | آثار انبار | هوش مصنوعی محلی')))
        self.setStatusBar(status)

        self.select_page("dashboard")

    def build_top_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("topBar")
        bar.setFixedHeight(62)

        layout = QHBoxLayout(bar)
        layout.setContentsMargins(18, 8, 18, 8)
        layout.setSpacing(14)

        app_title = QLabel("Halo AI Accounting")
        app_title.setObjectName("appTitle")

        company_label = QLabel(''.join([tr('شرکت: '), f'{self.settings.company_name}', tr(' | سال مالی: '), f'{self.settings.fiscal_year}']))
        company_label.setObjectName("mutedText")

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(app_title)
        title_box.addWidget(company_label)

        try:
            user = get_user()
            user_text = ''.join([tr('کاربر فعال: '), default_label("user", user["username"], user["display_name"]), ' (', code_label(user["role"]), ')'])
        except Exception:
            user_text = tr('کاربر فعال: نامشخص')

        self.user_label = QLabel(user_text)
        self.user_label.setObjectName("mutedText")

        ai_status = tr('AI لوکال: فعال') if self.settings.local_ai_enabled else tr('AI لوکال: غیرفعال')
        self.ai_label = QLabel(ai_status)
        self.ai_label.setObjectName("mutedText")

        layout.addLayout(title_box)
        layout.addStretch()
        try:
            lic = license_summary()
            license_text = ''.join([tr('لایسنس: '), f"{lic['edition_title']}", ' | ', f"{lic['days_left']}", tr(' روز')])
        except Exception:
            license_text = tr('لایسنس: نامشخص')
        self.license_label = QLabel(license_text)
        self.license_label.setObjectName("mutedText")

        layout.addWidget(self.license_label)
        layout.addWidget(self.ai_label)
        layout.addWidget(self.user_label)

        return bar


    def build_quick_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("quickBar")
        bar.setFixedHeight(62)

        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(10)

        dashboard_btn = QPushButton(tr('داشبورد'))
        dashboard_btn.setObjectName("ghostButton")
        dashboard_btn.clicked.connect(lambda checked=False: self.select_page("dashboard"))
        layout.addWidget(dashboard_btn)

        layout.addWidget(self.create_favorites_dropdown())

        for title, page_keys in QUICK_GROUPS:
            items = [(page_title(key), key) for key in page_keys if key in QUICK_PAGE_CATALOG]
            layout.addWidget(self.create_quick_dropdown(title, items))

        settings_btn = QPushButton(tr('تنظیم'))
        settings_btn.setObjectName("ghostButton")
        settings_btn.clicked.connect(lambda checked=False: self.select_page("quick_menu_settings"))
        layout.addWidget(settings_btn)

        layout.addStretch()
        return bar

    def create_favorites_dropdown(self) -> QToolButton:
        btn = QToolButton()
        btn.setText(tr('علاقه\u200cمندی\u200cها'))
        btn.setObjectName("quickDropButton")
        btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)

        menu = QMenu(self)
        menu.setLayoutDirection(layout_direction())

        pinned = normalize_quick_pins(getattr(self.settings, "quick_pinned_pages", []))
        if pinned:
            for key in pinned:
                self.add_page_action(menu, page_title(key), key)
            menu.addSeparator()
        else:
            empty_action = QAction(tr('هنوز آیتمی پین نشده'), self)
            empty_action.setEnabled(False)
            menu.addAction(empty_action)
            menu.addSeparator()

        self.add_page_action(menu, tr('تنظیم علاقه\u200cمندی\u200cها'), "quick_menu_settings")
        btn.setMenu(menu)
        return btn

    def create_quick_dropdown(self, title: str, items: list[tuple[str, str]]) -> QToolButton:
        btn = QToolButton()
        btn.setText(title)
        btn.setObjectName("quickDropButton")
        btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)

        menu = QMenu(self)
        menu.setLayoutDirection(layout_direction())
        for text, key in items:
            self.add_page_action(menu, text, key)
        btn.setMenu(menu)
        return btn

    def add_page_action(self, menu, text: str, page_key: str, shortcut: str | None = None) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(lambda checked=False, key=page_key: self.select_page(key))
        menu.addAction(action)
        return action

    def add_status_action(self, menu, text: str, message: str, shortcut: str | None = None) -> QAction:
        action = QAction(text, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(lambda: self.statusBar().showMessage(message, 7000))
        menu.addAction(action)
        return action

    def create_menu_bar(self) -> None:
        menubar = self.menuBar()
        menubar.setLayoutDirection(layout_direction())

        file_menu = menubar.addMenu(tr('فایل'))
        self.add_page_action(file_menu, tr('داشبورد'), "dashboard", "Ctrl+D")
        file_menu.addSeparator()
        self.add_page_action(file_menu, tr('نگهداری / بکاپ'), "maintenance")
        self.add_page_action(file_menu, tr('ابزارهای سیستم'), "system_tools")
        file_menu.addSeparator()
        exit_action = QAction(tr('خروج'), self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        tools_menu = menubar.addMenu(tr('ابزارها'))
        self.add_page_action(tools_menu, tr('ابزارهای سیستم'), "system_tools")
        self.add_page_action(tools_menu, tr('بررسی سلامت دیتابیس'), "system_tools")
        tools_menu.addSeparator()
        self.add_page_action(tools_menu, tr('نگهداری، خروجی و بکاپ'), "maintenance")
        self.add_page_action(tools_menu, tr('نقشه محصول تجاری'), "product_roadmap")
        tools_menu.addSeparator()
        self.add_status_action(tools_menu, tr('بازسازی مانده\u200cها'), tr('این ابزار در مرحله\u200cهای بعدی به صورت عملیاتی اضافه می\u200cشود.'))
        self.add_status_action(tools_menu, tr('بازمحاسبه بهای تمام\u200cشده'), tr('موتور بهای تمام\u200cشده اضافه شده؛ ابزار بازسازی کامل در مرحله\u200cهای بعدی تکمیل می\u200cشود.'))
        self.add_status_action(tools_menu, tr('تست اتصال هوش مصنوعی'), tr('تست کامل اتصال AI در مرحله\u200cهای بعدی به ابزارها اضافه می\u200cشود.'))

        settings_menu = menubar.addMenu(tr('تنظیمات'))
        self.add_page_action(settings_menu, tr('تنظیمات شرکت و سیستم'), "settings")
        self.add_page_action(settings_menu, tr('مدیریت کاربران و لاگ'), "management")
        self.add_page_action(settings_menu, tr('لایسنس و فعال\u200cسازی'), "license")
        settings_menu.addSeparator()
        self.add_status_action(settings_menu, tr('تنظیمات چاپگر فیش'), tr('تنظیمات چاپگر فیش در مرحله\u200cهای POS بعدی اضافه می\u200cشود.'))
        self.add_status_action(settings_menu, tr('تنظیمات منوی سریع'), tr('شخصی\u200cسازی منوی سریع در مرحله ۲۶ پیشنهاد شده است.'))

        reports_menu = menubar.addMenu(tr('مرکز گزارش\u200cها'))
        self.add_page_action(reports_menu, tr('مرکز گزارش\u200cها'), "report_center")
        reports_menu.addSeparator()
        self.add_page_action(reports_menu, tr('سود و زیان و دفتر حساب'), "reports")
        self.add_page_action(reports_menu, tr('مانده اشخاص'), "party_balances")
        self.add_page_action(reports_menu, tr('دفتر تفصیلی اشخاص'), "party_ledger")
        self.add_page_action(reports_menu, tr('سررسید چک\u200cها'), "due_checks")
        reports_menu.addSeparator()
        self.add_page_action(reports_menu, tr('سود کالا'), "product_profit")
        self.add_page_action(reports_menu, tr('ارزش موجودی'), "inventory_value")
        self.add_page_action(reports_menu, tr('هشدار موجودی'), "stock_alerts")
        reports_menu.addSeparator()
        self.add_page_action(reports_menu, tr('فروش روزانه POS'), "daily_pos_sales")
        self.add_page_action(reports_menu, tr('شیفت صندوق'), "pos_shift")

        lang_menu = menubar.addMenu("Language / زبان")
        for code, title in (("fa", "فارسی"), ("en", "English")):
            action = QAction(title, self)
            action.setCheckable(True)
            action.setChecked(code == get_language())
            action.setEnabled(code != get_language())
            action.triggered.connect(lambda checked=False, lang=code: self.switch_language(lang))
            lang_menu.addAction(action)

        help_menu = menubar.addMenu(tr('راهنما'))
        self.add_status_action(help_menu, tr('آموزش شروع سریع'), tr('راهنمای شروع سریع در مرحله مستندسازی اضافه می\u200cشود.'))
        self.add_page_action(help_menu, tr('نقشه محصول تجاری'), "product_roadmap")
        help_menu.addSeparator()
        self.add_status_action(help_menu, tr('درباره برنامه'), "Halo AI Accounting - Stage 25 | Commercial Menu Architecture")

    def switch_language(self, lang: str) -> None:
        if request_language_change(self, lang):
            QApplication.exit(42)

    def register_pages(self) -> None:
        page_defs = [
            PageDef("dashboard", tr('داشبورد مدیریتی'), ModernDashboardPage()),

            PageDef("pos", tr('فروش سریع / POS'), POSPage()),
            PageDef("sales_invoice", tr('فاکتور فروش'), InvoicePage("sales")),
            PageDef("returns", tr('برگشت فروش/خرید'), ReturnsPage()),
            PageDef("purchase_invoice", tr('فاکتور خرید'), InvoicePage("purchase")),

            PageDef("cashbank_ops", tr('دریافت و پرداخت'), CashBankPage()),
            PageDef("pos_shift", tr('شیفت صندوق'), POSShiftPage()),
            PageDef("checks", tr('چک\u200cهای دریافتی و پرداختی'), ChecksPage()),
            PageDef("cashbank_report", tr('صندوق و بانک'), CashBankReportPage()),

            PageDef("opening_balances", tr('اطلاعات اول دوره'), OpeningBalancesPage()),
            PageDef("balance_sheet", tr('ترازنامه'), BalanceSheetPage()),
            PageDef("receivables_payables", tr('دریافتنی / پرداختنی'), ReceivablesPayablesPage()),
            PageDef("account_review", tr('مرور حساب\u200cها'), AccountReviewPage()),
            PageDef("journal", tr('اسناد حسابداری'), JournalPage()),
            PageDef("accounts", tr('کدینگ حساب\u200cها'), AccountsPage()),

            PageDef("reports", tr('گزارش\u200cها'), ReportsPage()),
            PageDef("report_center", tr('مرکز گزارش\u200cها'), ReportCenterPage(self.select_page)),
            PageDef("party_balances", tr('مانده اشخاص'), PartyBalancesPage()),
            PageDef("party_ledger", tr('دفتر تفصیلی اشخاص'), PartyLedgerPage()),
            PageDef("due_checks", tr('سررسیدها'), DueChecksPage()),
            PageDef("product_profit", tr('گزارش سود کالا'), ProductProfitPage()),
            PageDef("sales_by_party", tr('فروش بر اساس مشتری'), SalesByPartyPage()),
            PageDef("daily_pos_sales", tr('فروش روزانه POS'), DailyPOSSalesPage()),
            PageDef("cancellation", tr('ابطال عملیات'), CancellationPage()),
            PageDef("inventory", tr('انبار و موجودی'), InventoryPage()),
            PageDef("inventory_value", tr('ارزش موجودی'), InventoryValuePage()),
            PageDef("stock_alerts", tr('هشدار موجودی'), StockAlertsPage()),

            PageDef("parties", tr('اشخاص'), PartiesPage()),
            PageDef("products", tr('کالا و خدمات'), ProductsPage()),

            PageDef("management", tr('مدیریت کاربران، شماره\u200cگذاری و لاگ'), ManagementPage()),
            PageDef("maintenance", tr('نگهداری، خروجی و بکاپ'), MaintenancePage()),
            PageDef("system_tools", tr('ابزارهای سیستم'), SystemToolsPage()),
            PageDef("license", tr('لایسنس و فعال\u200cسازی'), LicensePage()),
            PageDef("product_roadmap", tr('نقشه محصول تجاری'), ProductRoadmapPage()),
            PageDef("settings", tr('تنظیمات'), SettingsPage()),
            PageDef("quick_menu_settings", tr('تنظیم منوی سریع'), QuickMenuSettingsPage()),
        ]

        for page in page_defs:
            index = self.stack.addWidget(page.widget)
            self.pages[page.key] = index
            self.page_titles[page.key] = page.title

    def select_page(self, key: str) -> None:
        if key not in self.pages:
            return
        self.stack.setCurrentIndex(self.pages[key])
        self.page_header.setText(self.page_titles.get(key, ""))
        self.statusBar().showMessage(''.join([tr('صفحه فعال: '), f"{self.page_titles.get(key, '')}"]), 2500)


def main() -> int:
    initialize_database()
    ensure_user_passwords()
    create_demo_journal_if_empty()

    app = QApplication([sys.argv[0]])
    app.setLayoutDirection(layout_direction())
    locale = QLocale("fa_IR" if get_language() == "fa" else "en_US")
    QLocale.setDefault(locale)
    translator = QTranslator(app)
    if translator.load(locale, "qtbase", "_", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)
    app.setStyleSheet(DARK_STYLE)

    login = LoginDialog()
    if login.exec() != LoginDialog.DialogCode.Accepted:
        return 42 if login.restart_requested else 0

    win = MainWindow()
    win.show()

    return app.exec()
