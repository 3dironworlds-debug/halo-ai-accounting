from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QComboBox, QGroupBox, QGridLayout, QTableWidget, QTableWidgetItem,
    QMessageBox, QTabWidget, QTextEdit
)
from PySide6.QtCore import Qt

from app.accounting.accounts import list_accounts
from app.accounting.cashbank import list_cash_bank_accounts
from app.accounting.inventory import list_warehouses
from app.accounting.parties import list_parties
from app.accounting.products import list_products
from app.accounting.opening_balances import (
    RECEIVABLE_ACCOUNT,
    PAYABLE_ACCOUNT,
    post_cash_bank_opening_balance,
    post_party_opening_balance,
    post_account_opening_balance,
    post_inventory_opening_balance,
    list_opening_balance_entries,
    opening_balance_summary,
)
from app.core.money import parse_float, format_money
from app.ui.helpers import set_combo_items, current_combo_id
from app.ui.layout_utils import make_scroll_page, add_labeled_widget


ENTRY_LABELS = {
    "cash_bank": tr('صندوق/بانک'),
    "party": tr('شخص'),
    "account": tr('حساب'),
    "inventory": tr('کالا'),
}


class OpeningBalancesPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.date_cash = QLineEdit("1405/01/01")
        self.date_party = QLineEdit("1405/01/01")
        self.date_account = QLineEdit("1405/01/01")
        self.date_inventory = QLineEdit("1405/01/01")

        self.cash_bank_combo = QComboBox()
        self.cash_amount = QLineEdit("0")
        self.cash_desc = QLineEdit()

        self.party_combo = QComboBox()
        self.party_account_combo = QComboBox()
        self.party_side = QComboBox()
        self.party_side.addItem(tr('بدهکار'), "debit")
        self.party_side.addItem(tr('بستانکار'), "credit")
        self.party_amount = QLineEdit("0")
        self.party_desc = QLineEdit()

        self.account_combo = QComboBox()
        self.account_side = QComboBox()
        self.account_side.addItem(tr('بدهکار'), "debit")
        self.account_side.addItem(tr('بستانکار'), "credit")
        self.account_amount = QLineEdit("0")
        self.account_desc = QLineEdit()

        self.warehouse_combo = QComboBox()
        self.product_combo = QComboBox()
        self.inventory_qty = QLineEdit("0")
        self.inventory_cost = QLineEdit("0")
        self.inventory_desc = QLineEdit()

        self.history_table = QTableWidget(0, 11)
        self.history_table.setHorizontalHeaderLabels([
            "ID", tr('نوع'), tr('تاریخ'), tr('کد'), tr('عنوان'), tr('سمت'), tr('مبلغ'),
            tr('تعداد'), tr('بهای واحد'), tr('شماره سند'), tr('شرح')
        ])
        self.history_table.setColumnHidden(0, True)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setMinimumHeight(260)

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("sectionTitle")

        outer, content_layout = make_scroll_page(
            tr('اطلاعات اول دوره'),
            tr('ورود مانده ابتدای دوره برای صندوق/بانک، اشخاص، حساب\u200cها و موجودی کالا.'),
            min_width=1250,
        )

        warning = QTextEdit()
        warning.setReadOnly(True)
        warning.setMaximumHeight(95)
        warning.setPlainText(
            tr('هشدار: اطلاعات اول دوره را بهتر است قبل از شروع عملیات واقعی وارد کنی. هر ثبت در این صفحه سند حسابداری یا حرکت انبار ایجاد می\u200cکند و در تاریخچه باقی می\u200cماند.')
        )

        tabs = QTabWidget()
        tabs.addTab(self.build_cash_tab(), tr('صندوق و بانک'))
        tabs.addTab(self.build_party_tab(), tr('اشخاص'))
        tabs.addTab(self.build_account_tab(), tr('حساب\u200cها'))
        tabs.addTab(self.build_inventory_tab(), tr('کالا و انبار'))

        history_group = QGroupBox(tr('تاریخچه ثبت\u200cهای اول دوره'))
        history_layout = QVBoxLayout(history_group)
        refresh_btn = QPushButton(tr('به\u200cروزرسانی تاریخچه'))
        refresh_btn.clicked.connect(self.load_history)
        history_layout.addWidget(self.summary_label)
        history_layout.addWidget(refresh_btn)
        history_layout.addWidget(self.history_table)

        content_layout.addWidget(warning)
        content_layout.addWidget(tabs)
        content_layout.addWidget(history_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_base_data()
        self.load_history()

    def load_base_data(self) -> None:
        set_combo_items(self.cash_bank_combo, list_cash_bank_accounts(True), ("code", "title"), kind="cashbank")
        set_combo_items(self.party_combo, list_parties(active_only=True), ("code", "name"), kind="party")
        set_combo_items(self.warehouse_combo, list_warehouses(active_only=True), ("code", "title"), kind="warehouse")

        products = [p for p in list_products(active_only=True) if int(p.get("stock_tracking") or 0)]
        set_combo_items(self.product_combo, products, ("code", "title"))

        self.party_account_combo.clear()
        self.account_combo.clear()
        for acc in list_accounts():
            label = f"{acc['code']} - {acc['title']}"
            self.account_combo.addItem(label, acc["code"])
            if acc["code"] in {RECEIVABLE_ACCOUNT, PAYABLE_ACCOUNT}:
                self.party_account_combo.addItem(label, acc["code"])

        if self.party_account_combo.count() == 0:
            for acc in list_accounts():
                if acc["account_type"] in {"asset", "liability"}:
                    self.party_account_combo.addItem(f"{acc['code']} - {acc['title']}", acc["code"])

    def build_cash_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        group = QGroupBox(tr('مانده اول دوره صندوق و بانک'))
        grid = QGridLayout(group)
        add_labeled_widget(grid, 0, 0, tr('تاریخ'), self.date_cash)
        add_labeled_widget(grid, 0, 1, tr('صندوق/بانک'), self.cash_bank_combo)
        add_labeled_widget(grid, 0, 2, tr('مبلغ'), self.cash_amount)
        add_labeled_widget(grid, 2, 0, tr('شرح'), self.cash_desc)
        btn = QPushButton(tr('ثبت مانده صندوق/بانک'))
        btn.setObjectName("successButton")
        btn.clicked.connect(self.post_cash)
        grid.addWidget(btn, 3, 2)
        layout.addWidget(group)
        layout.addStretch()
        return w

    def build_party_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        group = QGroupBox(tr('مانده اول دوره اشخاص'))
        grid = QGridLayout(group)
        add_labeled_widget(grid, 0, 0, tr('تاریخ'), self.date_party)
        add_labeled_widget(grid, 0, 1, tr('شخص'), self.party_combo)
        add_labeled_widget(grid, 0, 2, tr('حساب مرتبط'), self.party_account_combo)
        add_labeled_widget(grid, 2, 0, tr('سمت مانده'), self.party_side)
        add_labeled_widget(grid, 2, 1, tr('مبلغ'), self.party_amount)
        add_labeled_widget(grid, 2, 2, tr('شرح'), self.party_desc)
        btn = QPushButton(tr('ثبت مانده شخص'))
        btn.setObjectName("successButton")
        btn.clicked.connect(self.post_party)
        grid.addWidget(btn, 4, 2)
        layout.addWidget(group)
        layout.addStretch()
        return w

    def build_account_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        group = QGroupBox(tr('مانده اول دوره حساب\u200cها'))
        grid = QGridLayout(group)
        add_labeled_widget(grid, 0, 0, tr('تاریخ'), self.date_account)
        add_labeled_widget(grid, 0, 1, tr('حساب'), self.account_combo)
        add_labeled_widget(grid, 0, 2, tr('سمت مانده'), self.account_side)
        add_labeled_widget(grid, 2, 0, tr('مبلغ'), self.account_amount)
        add_labeled_widget(grid, 2, 1, tr('شرح'), self.account_desc)
        btn = QPushButton(tr('ثبت مانده حساب'))
        btn.setObjectName("successButton")
        btn.clicked.connect(self.post_account)
        grid.addWidget(btn, 3, 2)
        layout.addWidget(group)
        layout.addStretch()
        return w

    def build_inventory_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        group = QGroupBox(tr('موجودی اول دوره کالا'))
        grid = QGridLayout(group)
        add_labeled_widget(grid, 0, 0, tr('تاریخ'), self.date_inventory)
        add_labeled_widget(grid, 0, 1, tr('انبار'), self.warehouse_combo)
        add_labeled_widget(grid, 0, 2, tr('کالا'), self.product_combo)
        add_labeled_widget(grid, 2, 0, tr('تعداد'), self.inventory_qty)
        add_labeled_widget(grid, 2, 1, tr('بهای واحد'), self.inventory_cost)
        add_labeled_widget(grid, 2, 2, tr('شرح'), self.inventory_desc)
        btn = QPushButton(tr('ثبت موجودی اول دوره کالا'))
        btn.setObjectName("successButton")
        btn.clicked.connect(self.post_inventory)
        grid.addWidget(btn, 4, 2)
        layout.addWidget(group)
        layout.addStretch()
        return w

    def post_cash(self) -> None:
        try:
            post_cash_bank_opening_balance(
                self.date_cash.text(),
                current_combo_id(self.cash_bank_combo) or 0,
                parse_float(self.cash_amount.text()),
                self.cash_desc.text(),
            )
            QMessageBox.information(self, tr('ثبت شد'), tr('مانده صندوق/بانک ثبت شد.'))
            self.load_history()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def post_party(self) -> None:
        try:
            post_party_opening_balance(
                self.date_party.text(),
                current_combo_id(self.party_combo) or 0,
                str(self.party_account_combo.currentData()),
                str(self.party_side.currentData()),
                parse_float(self.party_amount.text()),
                self.party_desc.text(),
            )
            QMessageBox.information(self, tr('ثبت شد'), tr('مانده شخص ثبت شد.'))
            self.load_history()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def post_account(self) -> None:
        try:
            post_account_opening_balance(
                self.date_account.text(),
                str(self.account_combo.currentData()),
                str(self.account_side.currentData()),
                parse_float(self.account_amount.text()),
                self.account_desc.text(),
            )
            QMessageBox.information(self, tr('ثبت شد'), tr('مانده حساب ثبت شد.'))
            self.load_history()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def post_inventory(self) -> None:
        try:
            post_inventory_opening_balance(
                self.date_inventory.text(),
                current_combo_id(self.warehouse_combo) or 0,
                current_combo_id(self.product_combo) or 0,
                parse_float(self.inventory_qty.text()),
                parse_float(self.inventory_cost.text()),
                self.inventory_desc.text(),
            )
            QMessageBox.information(self, tr('ثبت شد'), tr('موجودی اول دوره کالا ثبت شد.'))
            self.load_history()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def load_history(self) -> None:
        summary = opening_balance_summary()
        total = summary.get("total", {"count": 0, "amount": 0})
        self.summary_label.setText(''.join([tr('تعداد ثبت\u200cهای اول دوره: '), f"{total['count']}", tr(' | جمع مبلغ ثبت\u200cشده: '), f"{format_money(total['amount'])}"]))

        rows = list_opening_balance_entries()
        self.history_table.setRowCount(len(rows))
        keys = [
            "id", "entry_type", "entry_date", "entity_code", "entity_title", "side",
            "amount", "quantity", "unit_cost", "doc_no", "description"
        ]
        for r, row in enumerate(rows):
            for c, key in enumerate(keys):
                value = row.get(key, "")
                if key == "entry_type":
                    value = ENTRY_LABELS.get(str(value), str(value))
                elif key == "side":
                    value = tr('بدهکار') if value == "debit" else tr('بستانکار') if value == "credit" else value
                elif key in {"amount", "unit_cost"}:
                    value = format_money(value or 0)
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if key not in {"entity_title", "description"} else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.history_table.setItem(r, c, item)
        self.history_table.resizeColumnsToContents()
