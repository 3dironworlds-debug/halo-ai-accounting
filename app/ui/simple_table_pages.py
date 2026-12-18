from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QGroupBox, QHBoxLayout, QAbstractItemView
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHeaderView

from app.accounting.journal import trial_balance, profit_loss, account_ledger
from app.accounting.inventory import inventory_balance
from app.accounting.cashbank import cash_bank_balance
from app.accounting.business_reports import due_checks
from app.core.money import format_money
from app.ui.layout_utils import make_scroll_page


def fill_table(table: QTableWidget, rows: list[dict], keys: list[str]) -> None:
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, key in enumerate(keys):
            item = QTableWidgetItem(str(row.get(key, "")))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            table.setItem(r, c, item)
    table.resizeColumnsToContents()


class DashboardPage(QWidget):
    def __init__(self):
        super().__init__()

        self.cash_label = QLabel("0.00")
        self.cash_label.setObjectName("dashboardStatValue")
        self.creditor_label = QLabel("0.00")
        self.creditor_label.setObjectName("dashboardStatValue")
        self.debtor_label = QLabel("0.00")
        self.debtor_label.setObjectName("dashboardStatValue")
        self.checks_label = QLabel("0")
        self.checks_label.setObjectName("dashboardStatValue")
        self.check_amount_label = QLabel(tr('مبلغ: 0.00'))
        self.check_amount_label.setObjectName("mutedText")
        self.inventory_qty_label = QLabel("0.00")
        self.inventory_qty_label.setObjectName("dashboardStatValue")
        self.profit_label = QLabel("0.00")
        self.profit_label.setObjectName("dashboardStatValue")

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([tr('ردیف'), tr('کد حساب'), tr('عنوان'), tr('نوع'), tr('بدهکار'), tr('بستانکار')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(300)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی داشبورد'))
        self.refresh_btn.clicked.connect(self.load_data)

        outer, content_layout = make_scroll_page(
            tr('داشبورد مدیریتی'),
            tr('نمای خلاصه از وضعیت حسابداری، صندوق/بانک، انبار و چک\u200cها'),
            1280,
        )

        top_actions = QHBoxLayout()
        top_actions.addStretch()
        top_actions.addWidget(self.refresh_btn)
        content_layout.addLayout(top_actions)

        stats_grid = QVBoxLayout()

        row1 = QHBoxLayout()
        row1.addWidget(self.build_stat_card(tr('جمع بدهکار'), self.debtor_label, tr('کل گردش بدهکار ثبت\u200cشده')))
        row1.addWidget(self.build_stat_card(tr('جمع بستانکار'), self.creditor_label, tr('کل گردش بستانکار ثبت\u200cشده')))
        row1.addWidget(self.build_stat_card(tr('مانده صندوق و بانک'), self.cash_label, tr('بر اساس حساب\u200cهای نقد و بانک')))
        stats_grid.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(self.build_stat_card(tr('سود / زیان خالص'), self.profit_label, tr('گزارش اولیه بر پایه حساب\u200cهای درآمد و هزینه')))
        row2.addWidget(self.build_stat_card(tr('موجودی عددی کالا'), self.inventory_qty_label, tr('جمع مانده کالاهای موجودی\u200cدار')))
        row2.addWidget(self.build_stat_card(tr('چک\u200cهای در جریان'), self.checks_label, self.check_amount_label.text(), sub_label_widget=self.check_amount_label))
        stats_grid.addLayout(row2)

        balance_group = QGroupBox(tr('خلاصه تراز حساب\u200cها'))
        balance_layout = QVBoxLayout(balance_group)
        balance_hint = QLabel(tr('این بخش در مرحله ۱۸ بزرگ\u200cتر شده تا جدول تراز خواناتر باشد و اسکرول بهتری داشته باشد.'))
        balance_hint.setObjectName("mutedText")
        balance_layout.addWidget(balance_hint)
        balance_layout.addWidget(self.table)

        content_layout.addLayout(stats_grid)
        content_layout.addWidget(balance_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)
        self.load_data()

    def build_stat_card(self, title: str, value_widget: QLabel, subtitle: str, sub_label_widget: QLabel | None = None) -> QGroupBox:
        group = QGroupBox(title)
        lay = QVBoxLayout(group)
        lay.addWidget(value_widget)
        if sub_label_widget is not None:
            lay.addWidget(sub_label_widget)
        else:
            sub = QLabel(subtitle)
            sub.setObjectName("mutedText")
            lay.addWidget(sub)
        return group

    def load_data(self):
        rows = trial_balance()

        total_debit = sum(float(r["debit"] or 0) for r in rows)
        total_credit = sum(float(r["credit"] or 0) for r in rows)

        cash_balance = 0.0
        for row in cash_bank_balance():
            cash_balance += float(row["balance"] or 0)

        inventory_qty = 0.0
        for row in inventory_balance():
            inventory_qty += float(row["balance"] or 0)

        checks = due_checks()
        check_count = len(checks)
        check_amount = sum(float(r["amount"] or 0) for r in checks)

        pl = profit_loss()

        self.debtor_label.setText(format_money(total_debit))
        self.creditor_label.setText(format_money(total_credit))
        self.cash_label.setText(format_money(cash_balance))
        self.inventory_qty_label.setText(format_money(inventory_qty))
        self.profit_label.setText(format_money(pl["net_profit"]))
        self.checks_label.setText(str(check_count))
        self.check_amount_label.setText(''.join([tr('مبلغ: '), f'{format_money(check_amount)}']))

        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            vals = [
                r + 1,
                row["code"],
                row["title"],
                row["account_type"],
                format_money(row["debit"]),
                format_money(row["credit"]),
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(str(v))
                if c == 2:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                else:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(r, c, item)

        self.table.resizeRowsToContents()


class InventoryPage(QWidget):
    def __init__(self):
        super().__init__()
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([tr('کد انبار'), tr('نام انبار'), tr('کد کالا'), tr('نام کالا'), tr('واحد'), tr('ورودی'), tr('خروجی'), tr('مانده')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(420)
        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        outer, content_layout = make_scroll_page(tr('گزارش موجودی انبار'), tr('موجودی کالاهای کنترل\u200cموجودی\u200cدار'), 1100)
        content_layout.addWidget(self.refresh_btn)
        content_layout.addWidget(self.table)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)
        self.load_data()

    def load_data(self):
        rows = inventory_balance()
        fill_table(self.table, rows, ["warehouse_code", "warehouse_title", "product_code", "product_title", "unit", "quantity_in", "quantity_out", "balance"])


class CashBankReportPage(QWidget):
    def __init__(self):
        super().__init__()
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([tr('کد'), tr('عنوان'), tr('نوع'), tr('حساب'), tr('بدهکار'), tr('بستانکار'), tr('مانده')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(420)
        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        outer, content_layout = make_scroll_page(tr('گزارش صندوق و بانک'), tr('مانده حساب\u200cهای نقدی و بانکی'), 1000)
        content_layout.addWidget(self.refresh_btn)
        content_layout.addWidget(self.table)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)
        self.load_data()

    def load_data(self):
        rows = cash_bank_balance()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            vals = [row["code"], row["title"], row["kind"], row["account_code"], format_money(row["debit"]), format_money(row["credit"]), format_money(row["balance"])]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()


class ReportsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.pl_label = QLabel("")
        self.pl_label.setObjectName("sectionTitle")
        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels([tr('شماره سند'), tr('تاریخ'), tr('حساب'), tr('عنوان'), tr('شرح سند'), tr('شرح ردیف'), tr('بدهکار'), tr('بستانکار'), tr('طرف حساب'), tr('منبع')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(460)
        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی گزارش\u200cها'))
        self.refresh_btn.clicked.connect(self.load_data)

        outer, content_layout = make_scroll_page(tr('گزارش سود و زیان و دفتر حساب'), tr('دفتر حساب و سود/زیان اولیه سیستم'), 1250)
        content_layout.addWidget(self.refresh_btn)
        content_layout.addWidget(self.pl_label)
        content_layout.addWidget(self.table)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)
        self.load_data()

    def load_data(self):
        pl = profit_loss()
        self.pl_label.setText(''.join([tr('درآمد: '), f"{format_money(pl['revenue'])}", tr(' | هزینه: '), f"{format_money(pl['expense'])}", tr(' | سود/زیان خالص: '), f"{format_money(pl['net_profit'])}"]))
        rows = account_ledger()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            vals = [
                row["doc_no"], row["doc_date"], row["account_code"], row["account_title"],
                row["header_description"], row["line_description"], format_money(row["debit"]),
                format_money(row["credit"]), row.get("party_name") or "", row.get("source_type") or ""
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c not in (3,4,5,8) else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()
