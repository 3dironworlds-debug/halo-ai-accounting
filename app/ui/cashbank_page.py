from __future__ import annotations
from app.i18n import code_label, populate_code_combo, tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QTextEdit,
    QMessageBox, QGroupBox, QGridLayout, QSplitter, QListWidget, QListWidgetItem,
    QComboBox, QScrollArea
)
from PySide6.QtCore import Qt

from app.accounting.parties import list_parties
from app.accounting.cashbank import RPInput, list_cash_bank_accounts, create_receipt_payment, list_receipts_payments, get_rp_details
from app.ai.audit_service import audit_rp_with_ai
from app.core.money import parse_float, format_money
from app.ui.helpers import set_combo_items, current_combo_id


class CashBankPage(QWidget):
    def __init__(self):
        super().__init__()
        self.current_rp_id = None

        self.rp_type = QComboBox()
        populate_code_combo(self.rp_type, ["receipt_customer", "payment_vendor", "payment_expense"])
        self.rp_date = QLineEdit("1405/01/01")
        self.party_combo = QComboBox()
        self.cash_bank_combo = QComboBox()
        self.expense_account_code = QLineEdit("5100")
        self.amount = QLineEdit("0")
        self.description = QTextEdit()
        self.description.setMaximumHeight(120)

        form_group = QGroupBox(tr('ثبت دریافت / پرداخت'))
        grid = QGridLayout(form_group)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)

        fields = [
            (tr('نوع عملیات'), self.rp_type),
            (tr('تاریخ'), self.rp_date),
            (tr('شخص'), self.party_combo),
            (tr('صندوق/بانک'), self.cash_bank_combo),
            (tr('کد حساب هزینه'), self.expense_account_code),
            (tr('مبلغ'), self.amount),
        ]

        positions = [(0,0), (0,1), (2,0), (2,1), (4,0), (4,1)]
        for (label, widget), (row, col) in zip(fields, positions):
            t = QLabel(label)
            t.setObjectName("mutedText")
            grid.addWidget(t, row, col)
            grid.addWidget(widget, row+1, col)

        t = QLabel(tr('شرح'))
        t.setObjectName("mutedText")
        grid.addWidget(t, 6, 0, 1, 2)
        grid.addWidget(self.description, 7, 0, 1, 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        self.save_btn = QPushButton(tr('ثبت و ایجاد سند حسابداری'))
        self.save_btn.setObjectName("successButton")
        self.save_btn.clicked.connect(self.save_rp)

        self.ai_btn = QPushButton(tr('بررسی با AI'))
        self.ai_btn.clicked.connect(self.audit_current)

        self.reload_btn = QPushButton(tr('بارگذاری اطلاعات پایه'))
        self.reload_btn.clicked.connect(self.load_base_data)

        self.refresh_btn = QPushButton(tr('لیست عملیات'))
        self.refresh_btn.clicked.connect(self.load_list)

        ops_group = QGroupBox(tr('عملیات'))
        ops_grid = QGridLayout(ops_group)
        for i, btn in enumerate([self.save_btn, self.ai_btn, self.reload_btn, self.refresh_btn]):
            ops_grid.addWidget(btn, i // 2, i % 2)

        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.open_item)

        list_group = QGroupBox(tr('عملیات ثبت\u200cشده'))
        llay = QVBoxLayout(list_group)
        llay.addWidget(self.list_widget)

        self.details = QTextEdit()
        self.details.setReadOnly(True)

        det_group = QGroupBox(tr('جزئیات / نتیجه AI'))
        dlay = QVBoxLayout(det_group)
        dlay.addWidget(self.details)

        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0,0,0,0)
        ll.addWidget(form_group)
        ll.addWidget(ops_group)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setWidget(left)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0,0,0,0)
        rl.addWidget(list_group, 1)
        rl.addWidget(det_group, 1)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(right)
        splitter.addWidget(left_scroll)
        splitter.setSizes([430, 850])

        layout = QVBoxLayout(self)
        title = QLabel(tr('دریافت و پرداخت'))
        title.setObjectName("sectionTitle")
        hint = QLabel(tr('چیدمان این فرم برای جلوگیری از فشردگی و دیده نشدن متن\u200cها بازطراحی شده است.'))
        hint.setObjectName("mutedText")
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addWidget(splitter, 1)

        self.load_base_data()
        self.load_list()

    def load_base_data(self):
        set_combo_items(self.party_combo, list_parties(active_only=True), ("code", "name"), kind="party")
        set_combo_items(self.cash_bank_combo, list_cash_bank_accounts(True), ("code", "title"), kind="cashbank")

    def save_rp(self):
        try:
            party_id = current_combo_id(self.party_combo)
            if self.rp_type.currentData() == "payment_expense":
                party_id = None
            rp_id = create_receipt_payment(RPInput(
                rp_type=self.rp_type.currentData(),
                rp_date=self.rp_date.text(),
                party_id=party_id,
                cash_bank_id=current_combo_id(self.cash_bank_combo) or 0,
                amount=parse_float(self.amount.text()),
                description=self.description.toPlainText(),
                expense_account_code=self.expense_account_code.text().strip() or "5100"
            ))
            self.current_rp_id = rp_id
            QMessageBox.information(self, tr('ثبت شد'), tr('دریافت/پرداخت و سند حسابداری ثبت شد.'))
            self.load_list()
            self.show_item(rp_id)
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def load_list(self):
        self.list_widget.clear()
        for row in list_receipts_payments():
            item = QListWidgetItem(f"{row['rp_no']} | {code_label(row['rp_type'])} | {row['rp_date']} | {format_money(row['amount'])}")
            item.setData(Qt.UserRole, row["id"])
            self.list_widget.addItem(item)

    def open_item(self, item):
        self.current_rp_id = int(item.data(Qt.UserRole))
        self.show_item(self.current_rp_id)

    def show_item(self, rp_id):
        r = get_rp_details(rp_id)
        out = [
            ''.join([tr('شماره: '), f"{r['rp_no']}"]),
            ''.join([tr('نوع: '), f"{code_label(r['rp_type'])}"]),
            ''.join([tr('تاریخ: '), f"{r['rp_date']}"]),
            ''.join([tr('شخص: '), f"{r.get('party_name') or '-'}"]),
            ''.join([tr('صندوق/بانک: '), f"{r['cash_bank_title']}"]),
            ''.join([tr('مبلغ: '), f"{format_money(r['amount'])}"]),
            ''.join([tr('شماره سند: '), f"{r.get('journal_doc_no') or '-'}"]),
            ''.join([tr('شرح: '), f"{r.get('description') or ''}"])
        ]
        self.details.setPlainText("\n".join(out))

    def audit_current(self):
        if not self.current_rp_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک عملیات را انتخاب یا ثبت کنید.'))
            return
        self.details.setPlainText(tr('در حال بررسی با AI...'))
        result = audit_rp_with_ai(self.current_rp_id)
        self.show_item(self.current_rp_id)
        self.details.append(tr('\n\n--- نتیجه AI ---\n') + result.text)
