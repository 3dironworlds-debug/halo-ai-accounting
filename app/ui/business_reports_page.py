from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QLineEdit, QGroupBox, QHBoxLayout, QMessageBox, QComboBox
)
from PySide6.QtCore import Qt

from app.accounting.business_reports import (
    party_balances,
    party_ledger,
    party_list_for_combo,
    due_checks,
    product_profit_report,
    sales_by_party_report,
    export_party_balances_csv,
    export_party_ledger_csv,
    export_due_checks_csv,
    export_product_profit_csv,
    export_sales_by_party_csv,
)
from app.core.money import format_money
from app.ui.layout_utils import make_scroll_page


def set_table_rows(table: QTableWidget, rows: list[dict], keys: list[str], money_keys: set[str] | None = None) -> None:
    money_keys = money_keys or set()
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, key in enumerate(keys):
            value = row.get(key, "")
            if key in money_keys:
                value = format_money(value or 0)
            item = QTableWidgetItem(str(value))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            table.setItem(r, c, item)
    table.resizeColumnsToContents()


class PartyBalancesPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[dict] = []

        self.filter_box = QLineEdit()
        self.filter_box.setPlaceholderText(tr('فیلتر بر اساس کد، نام یا نوع شخص...'))
        self.filter_box.textChanged.connect(self.apply_filter)

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["ID", tr('کد'), tr('نام'), tr('نوع'), tr('بدهکار'), tr('بستانکار'), tr('مانده'), tr('طرف مانده')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(480)

        outer, content_layout = make_scroll_page(
            tr('مانده اشخاص'),
            tr('گزارش مانده مشتری\u200cها، فروشنده\u200cها و سایر اشخاص. این گزارش برای فروش محصول بسیار مهم است.'),
            min_width=1100,
        )

        top = QHBoxLayout()
        top.addWidget(self.filter_box)
        top.addWidget(self.refresh_btn)
        top.addWidget(self.export_btn)

        group = QGroupBox(tr('لیست مانده اشخاص'))
        group_layout = QVBoxLayout(group)
        group_layout.addLayout(top)
        group_layout.addWidget(self.table)

        content_layout.addWidget(group)
        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        self.rows = party_balances()
        self.apply_filter()

    def apply_filter(self) -> None:
        term = self.filter_box.text().strip().lower()
        rows = []
        for row in self.rows:
            text = f"{row['party_code']} {row['party_name']} {row['party_type']}".lower()
            if not term or term in text:
                rows.append(row)
        set_table_rows(
            self.table,
            rows,
            ["party_id", "party_code", "party_name", "party_type", "debit", "credit", "balance", "balance_side"],
            {"debit", "credit", "balance"},
        )

    def export_csv(self) -> None:
        try:
            path = export_party_balances_csv()
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))


class PartyLedgerPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.party_combo = QComboBox()
        self.refresh_parties_btn = QPushButton(tr('بارگذاری اشخاص'))
        self.refresh_parties_btn.clicked.connect(self.load_parties)

        self.load_btn = QPushButton(tr('نمایش دفتر تفصیلی'))
        self.load_btn.setObjectName("successButton")
        self.load_btn.clicked.connect(self.load_ledger)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.total_label = QLabel("")
        self.total_label.setObjectName("sectionTitle")

        self.table = QTableWidget(0, 12)
        self.table.setHorizontalHeaderLabels([
            tr('شماره سند'), tr('تاریخ'), tr('شرح سند'), tr('منبع'), tr('حساب'), tr('عنوان حساب'),
            tr('ردیف'), tr('شرح ردیف'), tr('بدهکار'), tr('بستانکار'), tr('کد شخص'), tr('نام شخص')
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(480)

        outer, content_layout = make_scroll_page(
            tr('دفتر تفصیلی اشخاص'),
            tr('ریز گردش حساب یک مشتری، فروشنده یا شخص را نمایش می\u200cدهد.'),
            min_width=1300,
        )

        top = QHBoxLayout()
        top.addWidget(self.party_combo)
        top.addWidget(self.refresh_parties_btn)
        top.addWidget(self.load_btn)
        top.addWidget(self.export_btn)

        group = QGroupBox(tr('گردش شخص'))
        group_layout = QVBoxLayout(group)
        group_layout.addLayout(top)
        group_layout.addWidget(self.total_label)
        group_layout.addWidget(self.table)

        content_layout.addWidget(group)
        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_parties()

    def load_parties(self) -> None:
        self.party_combo.clear()
        for p in party_list_for_combo():
            self.party_combo.addItem(f"{p['code']} - {p['name']} ({p['party_type']})", p["id"])

    def current_party_id(self) -> int | None:
        value = self.party_combo.currentData()
        return int(value) if value is not None else None

    def load_ledger(self) -> None:
        pid = self.current_party_id()
        if not pid:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک شخص را انتخاب کن.'))
            return

        rows = party_ledger(pid)
        debit = sum(float(r["debit"] or 0) for r in rows)
        credit = sum(float(r["credit"] or 0) for r in rows)
        balance = debit - credit
        self.total_label.setText(''.join([tr('جمع بدهکار: '), f'{format_money(debit)}', tr(' | جمع بستانکار: '), f'{format_money(credit)}', tr(' | مانده: '), f'{format_money(balance)}']))

        set_table_rows(
            self.table,
            rows,
            [
                "doc_no", "doc_date", "journal_description", "source_type", "account_code",
                "account_title", "line_no", "line_description", "debit", "credit",
                "party_code", "party_name"
            ],
            {"debit", "credit"},
        )

    def export_csv(self) -> None:
        try:
            pid = self.current_party_id()
            if not pid:
                raise ValueError(tr('شخص انتخاب نشده است.'))
            path = export_party_ledger_csv(pid)
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))


class DueChecksPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.total_label = QLabel("")
        self.total_label.setObjectName("sectionTitle")

        self.table = QTableWidget(0, 13)
        self.table.setHorizontalHeaderLabels([
            "ID", tr('شماره چک'), tr('نوع'), tr('تاریخ صدور'), tr('سررسید'), tr('مبلغ'), tr('وضعیت'),
            tr('بانک'), tr('شعبه'), tr('کد شخص'), tr('نام شخص'), tr('صندوق/بانک'), tr('شماره سند')
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)

        outer, content_layout = make_scroll_page(
            tr('سررسیدها'),
            tr('چک\u200cهای در جریان به ترتیب سررسید. برای بازار ایران این گزارش بسیار مهم است.'),
            min_width=1350,
        )

        top = QHBoxLayout()
        top.addWidget(self.refresh_btn)
        top.addWidget(self.export_btn)
        top.addStretch()

        group = QGroupBox(tr('چک\u200cهای در جریان'))
        group_layout = QVBoxLayout(group)
        group_layout.addLayout(top)
        group_layout.addWidget(self.total_label)
        group_layout.addWidget(self.table)

        content_layout.addWidget(group)
        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        rows = due_checks()
        total = sum(float(r["amount"] or 0) for r in rows)
        self.total_label.setText(''.join([tr('تعداد چک\u200cهای در جریان: '), f'{len(rows)}', tr(' | جمع مبلغ: '), f'{format_money(total)}']))
        set_table_rows(
            self.table,
            rows,
            [
                "id", "check_no", "check_type", "issue_date", "due_date", "amount", "status",
                "bank_name", "branch_name", "party_code", "party_name", "cash_bank_title", "journal_doc_no"
            ],
            {"amount"},
        )

    def export_csv(self) -> None:
        try:
            path = export_due_checks_csv()
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))


class ProductProfitPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.total_label = QLabel("")
        self.total_label.setObjectName("sectionTitle")

        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels([
            "ID", tr('کد کالا'), tr('عنوان'), tr('نوع'), tr('واحد'), tr('تعداد فروش'),
            tr('مبلغ فروش'), tr('بهای میانگین'), tr('سود کالا'), tr('حاشیه سود %')
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)

        outer, content_layout = make_scroll_page(
            tr('گزارش سود کالا'),
            tr('سود کالا در مرحله ۱۹ با میانگین موزون موجودی دقیق\u200cتر شده است.'),
            min_width=1250,
        )

        top = QHBoxLayout()
        top.addWidget(self.refresh_btn)
        top.addWidget(self.export_btn)
        top.addStretch()

        group = QGroupBox(tr('سود فروش کالا/خدمت'))
        group_layout = QVBoxLayout(group)
        group_layout.addLayout(top)
        group_layout.addWidget(self.total_label)
        group_layout.addWidget(self.table)

        content_layout.addWidget(group)
        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        rows = product_profit_report()
        total_sales = sum(float(r["sales_amount"] or 0) for r in rows)
        total_profit = sum(float(r["estimated_profit"] or 0) for r in rows)
        self.total_label.setText(''.join([tr('جمع فروش: '), f'{format_money(total_sales)}', tr(' | سود تقریبی: '), f'{format_money(total_profit)}']))
        set_table_rows(
            self.table,
            rows,
            [
                "product_id", "product_code", "product_title", "item_type", "unit",
                "sold_quantity", "sales_amount", "estimated_cost", "estimated_profit",
                "profit_margin_percent"
            ],
            {"sales_amount", "estimated_cost", "estimated_profit"},
        )

    def export_csv(self) -> None:
        try:
            path = export_product_profit_csv()
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))


class SalesByPartyPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", tr('کد شخص'), tr('نام شخص'), tr('نوع'), tr('تعداد فاکتور'), tr('جمع فروش')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)

        outer, content_layout = make_scroll_page(
            tr('گزارش فروش بر اساس مشتری'),
            tr('این گزارش برای تحلیل مشتری\u200cهای پرفروش و فروش دوره\u200cای پایه استفاده می\u200cشود.'),
            min_width=1050,
        )

        top = QHBoxLayout()
        top.addWidget(self.refresh_btn)
        top.addWidget(self.export_btn)
        top.addStretch()

        group = QGroupBox(tr('فروش بر اساس شخص'))
        group_layout = QVBoxLayout(group)
        group_layout.addLayout(top)
        group_layout.addWidget(self.table)

        content_layout.addWidget(group)
        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        rows = sales_by_party_report()
        set_table_rows(
            self.table,
            rows,
            ["party_id", "party_code", "party_name", "party_type", "invoice_count", "sales_total"],
            {"sales_total"},
        )

    def export_csv(self) -> None:
        try:
            path = export_sales_by_party_csv()
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
