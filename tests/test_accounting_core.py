from app.accounting.journal import JournalLineInput, validate_journal
from app.accounting.invoices import InvoiceInput, InvoiceLineInput, calculate_line, validate_invoice
from app.accounting.cashbank import RPInput, validate_rp

def test_balanced_journal_is_valid():
    assert validate_journal([
        JournalLineInput("1110", "cash", 100, 0),
        JournalLineInput("3100", "capital", 0, 100),
    ]) == []

def test_unbalanced_journal_has_error():
    errors = validate_journal([
        JournalLineInput("1110", "cash", 100, 0),
        JournalLineInput("3100", "capital", 0, 90),
    ])
    assert any("برابر نیست" in e for e in errors)

def test_invoice_line_calculation():
    result = calculate_line(InvoiceLineInput(1, "", 2, 100, 10))
    assert result["gross_amount"] == 200
    assert result["net_amount"] == 190

def test_invoice_requires_party():
    errors = validate_invoice(InvoiceInput("1405/01/01", 0, None, "", []), "sales")
    assert any("شخص" in e for e in errors)

def test_rp_requires_amount():
    errors = validate_rp(RPInput("receipt_customer", "1405/01/01", 1, 1, 0, ""))
    assert any("مبلغ" in e for e in errors)


from app.accounting.checks import CheckInput, validate_check

def test_check_requires_amount():
    errors = validate_check(CheckInput(
        check_no="CH-1",
        check_type="received",
        issue_date="1405/01/01",
        due_date="1405/01/10",
        party_id=1,
        cash_bank_id=1,
        bank_name="",
        branch_name="",
        amount=0,
        description=""
    ))
    assert any("مبلغ" in e for e in errors)


from app.core.numbering import preview_number
from app.core.security import ROLE_PERMISSIONS

def test_roles_have_viewer():
    assert "view_reports" in ROLE_PERMISSIONS["viewer"]

def test_number_preview_function_exists():
    # This test only checks callable import; database initialization happens in app startup.
    assert callable(preview_number)


def test_stage6_sidebar_files_importable():
    from app.ui.modern_dashboard_page import ModernDashboardPage
    from app.ui.main_window import MainWindow
    assert ModernDashboardPage is not None
    assert MainWindow is not None


def test_stage7_top_menu_main_window_importable():
    from app.ui.main_window import MainWindow
    assert MainWindow is not None


def test_stage8_responsive_pages_importable():
    from app.ui.checks_page import ChecksPage
    from app.ui.cashbank_page import CashBankPage
    from app.ui.management_page import ManagementPage
    assert ChecksPage is not None
    assert CashBankPage is not None
    assert ManagementPage is not None


def test_stage9_professional_invoice_page_importable():
    from app.ui.invoice_page import InvoicePage, ProductSearchDialog, TotalCard
    assert InvoicePage is not None
    assert ProductSearchDialog is not None
    assert TotalCard is not None


def test_stage10_full_width_invoice_page_importable():
    from app.ui.invoice_page import InvoicePage, ProductSearchDialog, TotalCard
    assert InvoicePage is not None
    assert ProductSearchDialog is not None
    assert TotalCard is not None


def test_stage11_layout_pages_importable():
    from app.ui.parties_page import PartiesPage
    from app.ui.products_page import ProductsPage
    from app.ui.accounts_page import AccountsPage
    from app.ui.invoice_page import InvoicePage
    assert PartiesPage is not None
    assert ProductsPage is not None
    assert AccountsPage is not None
    assert InvoicePage is not None


def test_stage12_unified_pages_importable():
    from app.ui.layout_utils import make_scroll_page
    from app.ui.journal_page import JournalPage
    from app.ui.settings_page import SettingsPage
    from app.ui.maintenance_page import MaintenancePage
    assert make_scroll_page is not None
    assert JournalPage is not None
    assert SettingsPage is not None
    assert MaintenancePage is not None


def test_stage13_password_hashing():
    from app.core.security import hash_password, verify_password
    stored = hash_password("secret123")
    assert verify_password("secret123", stored)
    assert not verify_password("wrong", stored)

def test_stage13_login_dialog_importable():
    from app.ui.login_dialog import LoginDialog
    assert LoginDialog is not None


def test_stage14_controlled_edit_importable():
    from app.accounting.parties import update_party, deactivate_party
    from app.accounting.products import update_product, deactivate_product
    from app.accounting.accounts import update_account, deactivate_account
    assert update_party is not None
    assert deactivate_party is not None
    assert update_product is not None
    assert deactivate_product is not None
    assert update_account is not None
    assert deactivate_account is not None


def test_stage15_license_manager():
    from app.core.license_manager import get_machine_fingerprint, make_request_code, generate_license_for_tool
    fp = get_machine_fingerprint()
    assert len(fp) == 32
    assert make_request_code()
    data = generate_license_for_tool(fp, "company", 30, "Test Customer")
    assert "activation_code" in data

def test_stage15_commercial_pages_importable():
    from app.ui.license_page import LicensePage
    from app.ui.product_roadmap_page import ProductRoadmapPage
    assert LicensePage is not None
    assert ProductRoadmapPage is not None


def test_stage16_business_reports_importable():
    from app.accounting.business_reports import party_balances, party_ledger, due_checks, product_profit_report
    from app.ui.business_reports_page import PartyBalancesPage, PartyLedgerPage, DueChecksPage, ProductProfitPage
    assert party_balances is not None
    assert party_ledger is not None
    assert due_checks is not None
    assert product_profit_report is not None
    assert PartyBalancesPage is not None
    assert PartyLedgerPage is not None
    assert DueChecksPage is not None
    assert ProductProfitPage is not None


def test_stage17_cancellation_importable():
    from app.accounting.cancellations import cancel_invoice, cancel_receipt_payment, cancel_check, list_cancel_candidates
    from app.ui.cancellation_page import CancellationPage
    assert cancel_invoice is not None
    assert cancel_receipt_payment is not None
    assert cancel_check is not None
    assert list_cancel_candidates is not None
    assert CancellationPage is not None


def test_stage18_dashboard_importable():
    from app.ui.simple_table_pages import DashboardPage
    assert DashboardPage is not None


def test_stage19_costing_importable():
    from app.accounting.costing import weighted_average_inventory_value, product_profit_weighted_average
    from app.ui.inventory_value_page import InventoryValuePage
    assert weighted_average_inventory_value is not None
    assert product_profit_weighted_average is not None
    assert InventoryValuePage is not None


def test_stage20_inventory_controls_importable():
    from app.accounting.inventory_controls import current_stock_balance, low_stock_report, validate_sales_stock_availability
    from app.ui.stock_alerts_page import StockAlertsPage
    assert current_stock_balance is not None
    assert low_stock_report is not None
    assert validate_sales_stock_availability is not None
    assert StockAlertsPage is not None


def test_stage21_pos_importable():
    from app.accounting.pos import POSInput, POSLineInput, calculate_pos_totals, create_pos_sale
    from app.ui.pos_page import POSPage
    assert POSInput is not None
    assert POSLineInput is not None
    assert calculate_pos_totals([POSLineInput(1, "", 2, 10, 1)])["net"] == 19
    assert create_pos_sale is not None
    assert POSPage is not None


def test_stage22_pos_hold_importable():
    from app.accounting.pos_hold import save_held_sale, list_held_sales, load_held_sale, delete_held_sale
    from app.ui.pos_page import POSPage
    assert save_held_sale is not None
    assert list_held_sales is not None
    assert load_held_sale is not None
    assert delete_held_sale is not None
    assert POSPage is not None


def test_stage23_pos_shift_importable():
    from app.accounting.pos_shift import get_active_shift, list_shifts, daily_pos_sales_report
    from app.ui.pos_shift_page import POSShiftPage
    from app.ui.daily_pos_sales_page import DailyPOSSalesPage
    assert get_active_shift is not None
    assert list_shifts is not None
    assert daily_pos_sales_report is not None
    assert POSShiftPage is not None
    assert DailyPOSSalesPage is not None


def test_stage24_main_window_importable():
    from app.ui.main_window import MainWindow
    assert MainWindow is not None


def test_stage25_menu_pages_importable():
    from app.ui.system_tools_page import SystemToolsPage
    from app.ui.report_center_page import ReportCenterPage
    from app.accounting.system_tools import sqlite_health_check, format_health_report
    assert SystemToolsPage is not None
    assert ReportCenterPage is not None
    assert sqlite_health_check is not None
    assert format_health_report is not None


def test_stage26_quick_menu_importable():
    from app.core.quick_menu import QUICK_PAGE_CATALOG, normalize_quick_pins, DEFAULT_PINNED_QUICK_PAGES
    from app.ui.quick_menu_settings_page import QuickMenuSettingsPage
    assert "pos" in QUICK_PAGE_CATALOG
    assert normalize_quick_pins(["pos", "missing", "pos"]) == ["pos"]
    assert DEFAULT_PINNED_QUICK_PAGES
    assert QuickMenuSettingsPage is not None


def test_stage27_opening_balances_importable():
    from app.accounting.opening_balances import post_cash_bank_opening_balance, post_party_opening_balance, post_inventory_opening_balance
    from app.ui.opening_balances_page import OpeningBalancesPage
    assert post_cash_bank_opening_balance is not None
    assert post_party_opening_balance is not None
    assert post_inventory_opening_balance is not None
    assert OpeningBalancesPage is not None


def test_stage28_theme_has_tabs():
    from app.ui.theme import DARK_STYLE
    assert "QTabWidget::pane" in DARK_STYLE
    assert "QTabBar::tab:selected" in DARK_STYLE


def test_stage29_financial_statements_importable():
    from app.accounting.financial_statements import balance_sheet, receivables_payables, account_balances
    from app.ui.financial_statement_pages import BalanceSheetPage, ReceivablesPayablesPage, AccountReviewPage
    assert balance_sheet is not None
    assert receivables_payables is not None
    assert account_balances is not None
    assert BalanceSheetPage is not None
    assert ReceivablesPayablesPage is not None
    assert AccountReviewPage is not None


def test_stage30_returns_importable():
    from app.accounting.returns import create_return, list_returnable_invoices, get_invoice_return_context, list_returns
    from app.ui.returns_page import ReturnsPage
    assert create_return is not None
    assert list_returnable_invoices is not None
    assert get_invoice_return_context is not None
    assert list_returns is not None
    assert ReturnsPage is not None
