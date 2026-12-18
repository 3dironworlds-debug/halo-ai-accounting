from __future__ import annotations
from app.i18n import code_label, populate_code_combo, tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QTextEdit,
    QMessageBox, QGroupBox, QGridLayout, QSplitter, QListWidget, QListWidgetItem,
    QComboBox, QScrollArea
)
from PySide6.QtCore import Qt

from app.accounting.parties import list_parties
from app.accounting.cashbank import list_cash_bank_accounts
from app.accounting.checks import (
    CheckInput,
    create_check,
    list_checks,
    get_check_details,
    settle_check,
    change_check_status,
)
from app.ai.audit_service import audit_check_with_ai
from app.core.money import parse_float, format_money
from app.ui.helpers import set_combo_items, current_combo_id


class ChecksPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.current_check_id: int | None = None

        self.check_type = QComboBox()
        populate_code_combo(self.check_type, ["received", "paid"])

        self.check_no = QLineEdit()
        self.issue_date = QLineEdit("1405/01/01")
        self.due_date = QLineEdit("1405/01/15")
        self.party_combo = QComboBox()
        self.cash_bank_combo = QComboBox()
        self.bank_name = QLineEdit()
        self.branch_name = QLineEdit()
        self.amount = QLineEdit("0")
        self.description = QTextEdit()
        self.description.setMaximumHeight(120)

        form_group = QGroupBox(tr('ثبت چک دریافتی / پرداختی'))
        form_grid = QGridLayout(form_group)
        form_grid.setHorizontalSpacing(16)
        form_grid.setVerticalSpacing(10)

        fields = [
            (tr('نوع چک'), self.check_type),
            (tr('شماره چک'), self.check_no),
            (tr('تاریخ دریافت/صدور'), self.issue_date),
            (tr('تاریخ سررسید'), self.due_date),
            (tr('طرف حساب'), self.party_combo),
            (tr('صندوق/بانک تسویه'), self.cash_bank_combo),
            (tr('نام بانک چک'), self.bank_name),
            (tr('شعبه'), self.branch_name),
            (tr('مبلغ'), self.amount),
        ]

        positions = [
            (0, 0), (0, 1),
            (2, 0), (2, 1),
            (4, 0), (4, 1),
            (6, 0), (6, 1),
            (8, 0),
        ]

        for (label, widget), (row, col) in zip(fields, positions):
            title = QLabel(label)
            title.setObjectName("mutedText")
            form_grid.addWidget(title, row, col)
            form_grid.addWidget(widget, row + 1, col)

        desc_label = QLabel(tr('شرح'))
        desc_label.setObjectName("mutedText")
        form_grid.addWidget(desc_label, 8, 1)
        form_grid.addWidget(self.description, 9, 0, 1, 2)

        form_grid.setColumnStretch(0, 1)
        form_grid.setColumnStretch(1, 1)

        self.save_btn = QPushButton(tr('ثبت چک'))
        self.save_btn.setObjectName("successButton")
        self.save_btn.clicked.connect(self.save_check)

        self.settle_btn = QPushButton(tr('وصول / پاس کردن چک انتخاب\u200cشده'))
        self.settle_btn.clicked.connect(self.settle_current)

        self.bounce_btn = QPushButton(tr('برگشت زدن'))
        self.bounce_btn.setObjectName("dangerButton")
        self.bounce_btn.clicked.connect(lambda: self.change_status_current("bounced"))

        self.cancel_btn = QPushButton(tr('باطل کردن'))
        self.cancel_btn.clicked.connect(lambda: self.change_status_current("cancelled"))

        self.ai_btn = QPushButton(tr('بررسی با AI'))
        self.ai_btn.clicked.connect(self.audit_current)

        self.reload_btn = QPushButton(tr('بارگذاری اطلاعات پایه'))
        self.reload_btn.clicked.connect(self.load_base_data)

        self.refresh_btn = QPushButton(tr('لیست چک\u200cها'))
        self.refresh_btn.clicked.connect(self.load_checks)

        buttons_group = QGroupBox(tr('عملیات'))
        buttons_grid = QGridLayout(buttons_group)
        buttons_grid.setHorizontalSpacing(10)
        buttons_grid.setVerticalSpacing(10)

        button_list = [
            self.save_btn, self.settle_btn, self.bounce_btn,
            self.cancel_btn, self.ai_btn, self.reload_btn, self.refresh_btn
        ]

        for i, btn in enumerate(button_list):
            buttons_grid.addWidget(btn, i // 3, i % 3)

        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.open_check)

        list_group = QGroupBox(tr('لیست چک\u200cها بر اساس سررسید'))
        list_layout = QVBoxLayout(list_group)
        list_layout.addWidget(self.list_widget)

        self.details = QTextEdit()
        self.details.setReadOnly(True)

        details_group = QGroupBox(tr('جزئیات / نتیجه AI'))
        details_layout = QVBoxLayout(details_group)
        details_layout.addWidget(self.details)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(form_group)
        left_layout.addWidget(buttons_group)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(list_group, 1)
        right_layout.addWidget(details_group, 1)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(right)
        splitter.addWidget(left_scroll)
        splitter.setSizes([420, 860])

        layout = QVBoxLayout(self)
        header = QLabel(tr('چک\u200cهای دریافتی و پرداختی'))
        header.setObjectName("sectionTitle")
        hint = QLabel(tr('چیدمان این صفحه برای جلوگیری از هم\u200cپوشانی و نصفه دیده شدن متن\u200cها بازطراحی شده است.'))
        hint.setObjectName("mutedText")
        layout.addWidget(header)
        layout.addWidget(hint)
        layout.addWidget(splitter, 1)

        self.load_base_data()
        self.load_checks()

    def load_base_data(self) -> None:
        set_combo_items(self.party_combo, list_parties(active_only=True), ("code", "name"), kind="party")
        set_combo_items(self.cash_bank_combo, list_cash_bank_accounts(True), ("code", "title"), kind="cashbank")

    def save_check(self) -> None:
        try:
            check_id = create_check(
                CheckInput(
                    check_no=self.check_no.text(),
                    check_type=self.check_type.currentData(),
                    issue_date=self.issue_date.text(),
                    due_date=self.due_date.text(),
                    party_id=current_combo_id(self.party_combo) or 0,
                    cash_bank_id=current_combo_id(self.cash_bank_combo),
                    bank_name=self.bank_name.text(),
                    branch_name=self.branch_name.text(),
                    amount=parse_float(self.amount.text()),
                    description=self.description.toPlainText(),
                )
            )
            self.current_check_id = check_id
            QMessageBox.information(self, tr('ثبت شد'), tr('چک با موفقیت ثبت شد.'))
            self.load_checks()
            self.show_check(check_id)
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def load_checks(self) -> None:
        self.list_widget.clear()
        for row in list_checks("all"):
            kind = tr('دریافتی') if row["check_type"] == "received" else tr('پرداختی')
            item = QListWidgetItem(
                f"{row['due_date']} | {kind} | {row['check_no']} | {row['party_name']} | {format_money(row['amount'])} | {code_label(row['status'])}"
            )
            item.setData(Qt.UserRole, row["id"])
            self.list_widget.addItem(item)

    def open_check(self, item: QListWidgetItem) -> None:
        self.current_check_id = int(item.data(Qt.UserRole))
        self.show_check(self.current_check_id)

    def show_check(self, check_id: int) -> None:
        c = get_check_details(check_id)
        out = [
            ''.join([tr('شماره داخلی: '), f"{c['id']}"]),
            ''.join([tr('شماره چک: '), f"{c['check_no']}"]),
            ''.join([tr('نوع: '), f"{(tr('دریافتی') if c['check_type'] == 'received' else tr('پرداختی'))}"]),
            ''.join([tr('تاریخ دریافت/صدور: '), f"{c['issue_date']}"]),
            ''.join([tr('سررسید: '), f"{c['due_date']}"]),
            ''.join([tr('طرف حساب: '), f"{c['party_code']}", ' - ', f"{c['party_name']}"]),
            ''.join([tr('بانک چک: '), f"{c.get('bank_name') or '-'}"]),
            ''.join([tr('شعبه: '), f"{c.get('branch_name') or '-'}"]),
            ''.join([tr('صندوق/بانک تسویه: '), f"{c.get('cash_bank_title') or '-'}"]),
            ''.join([tr('مبلغ: '), f"{format_money(c['amount'])}"]),
            ''.join([tr('وضعیت: '), f"{code_label(c['status'])}"]),
            ''.join([tr('تاریخ تسویه: '), f"{c.get('settlement_date') or '-'}"]),
            ''.join([tr('شماره سند حسابداری: '), f"{c.get('journal_doc_no') or '-'}"]),
            ''.join([tr('شرح: '), f"{c.get('description') or ''}"]),
        ]
        self.details.setPlainText("\n".join(out))

    def settle_current(self) -> None:
        if not self.current_check_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک چک را انتخاب کنید.'))
            return
        try:
            journal_id = settle_check(
                self.current_check_id,
                self.due_date.text().strip() or self.issue_date.text().strip(),
                current_combo_id(self.cash_bank_combo),
            )
            QMessageBox.information(self, tr('ثبت شد'), ''.join([tr('چک تسویه شد و سند شماره داخلی '), f'{journal_id}', tr(' ساخته شد.')]))
            self.load_checks()
            self.show_check(self.current_check_id)
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def change_status_current(self, status: str) -> None:
        if not self.current_check_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک چک را انتخاب کنید.'))
            return
        try:
            change_check_status(self.current_check_id, status)
            self.load_checks()
            self.show_check(self.current_check_id)
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def audit_current(self) -> None:
        if not self.current_check_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک چک را انتخاب کنید.'))
            return
        self.details.setPlainText(tr('در حال بررسی با AI...'))
        result = audit_check_with_ai(self.current_check_id)
        self.show_check(self.current_check_id)
        self.details.append(tr('\n\n--- نتیجه AI ---\n') + result.text)
