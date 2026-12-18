from __future__ import annotations
from app.i18n import code_label, populate_code_combo, tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QLineEdit, QTextEdit,
    QMessageBox, QGroupBox, QFormLayout, QComboBox, QTableWidget, QTableWidgetItem,
    QSpinBox, QGridLayout, QScrollArea
)
from PySide6.QtCore import Qt

from app.core.security import list_users, create_user, set_current_user, get_user, set_user_password
from app.core.numbering import list_numbering_settings, update_numbering_setting, preview_number
from app.core.audit import list_audit_trail, log_action
from app.accounting.journal import lock_journal
from app.core.maintenance import (
    export_trial_balance_excel,
    export_ledger_excel,
    export_inventory_excel,
    export_cash_bank_excel,
    export_checks_excel,
    create_invoice_print_html,
)


class ManagementPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.user_combo = QComboBox()
        self.user_combo.currentIndexChanged.connect(self.change_current_user)

        self.new_username = QLineEdit()
        self.new_display_name = QLineEdit()
        self.new_role = QComboBox()
        populate_code_combo(self.new_role, ["admin", "accountant", "cashier", "viewer"])
        self.new_password = QLineEdit()
        self.new_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_password.setPlaceholderText(tr('رمز عبور کاربر جدید'))

        self.add_user_btn = QPushButton(tr('ساخت کاربر'))
        self.add_user_btn.setObjectName("successButton")
        self.add_user_btn.clicked.connect(self.add_user)

        user_form = QFormLayout()
        user_form.addRow(tr('کاربر فعال'), self.user_combo)
        user_form.addRow(tr('نام کاربری جدید'), self.new_username)
        user_form.addRow(tr('نام نمایشی'), self.new_display_name)
        user_form.addRow(tr('نقش'), self.new_role)
        user_form.addRow(tr('رمز عبور'), self.new_password)
        user_form.addRow("", self.add_user_btn)

        user_group = QGroupBox(tr('کاربران و نقش\u200cها'))
        user_group.setLayout(user_form)

        self.password_user_combo = QComboBox()
        self.password_new = QLineEdit()
        self.password_new.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_new.setPlaceholderText(tr('رمز جدید'))
        self.change_password_btn = QPushButton(tr('تغییر رمز کاربر انتخاب\u200cشده'))
        self.change_password_btn.clicked.connect(self.change_password)

        pass_form = QFormLayout()
        pass_form.addRow(tr('کاربر'), self.password_user_combo)
        pass_form.addRow(tr('رمز جدید'), self.password_new)
        pass_form.addRow("", self.change_password_btn)

        pass_group = QGroupBox(tr('تغییر رمز'))
        pass_group.setLayout(pass_form)

        self.num_entity = QComboBox()
        self.num_prefix = QLineEdit()
        self.num_next = QSpinBox()
        self.num_next.setRange(1, 999999999)
        self.num_padding = QSpinBox()
        self.num_padding.setRange(1, 12)
        self.num_preview = QLabel("-")
        self.num_preview.setObjectName("sectionTitle")
        self.num_entity.currentIndexChanged.connect(self.load_numbering_selected)

        self.save_number_btn = QPushButton(tr('ذخیره شماره\u200cگذاری'))
        self.save_number_btn.clicked.connect(self.save_numbering)

        num_form = QFormLayout()
        num_form.addRow(tr('نوع'), self.num_entity)
        num_form.addRow(tr('پیشوند'), self.num_prefix)
        num_form.addRow(tr('شماره بعدی'), self.num_next)
        num_form.addRow(tr('طول شماره'), self.num_padding)
        num_form.addRow(tr('پیش\u200cنمایش'), self.num_preview)
        num_form.addRow("", self.save_number_btn)

        num_group = QGroupBox(tr('شماره\u200cگذاری حرفه\u200cای'))
        num_group.setLayout(num_form)

        self.journal_id_to_lock = QLineEdit()
        self.lock_btn = QPushButton(tr('قفل سند'))
        self.lock_btn.clicked.connect(self.lock_selected_journal)

        lock_form = QFormLayout()
        lock_form.addRow(tr('شناسه داخلی سند'), self.journal_id_to_lock)
        lock_form.addRow("", self.lock_btn)

        lock_group = QGroupBox(tr('قفل سند حسابداری'))
        lock_group.setLayout(lock_form)

        self.export_tb_btn = QPushButton(tr('Excel تراز'))
        self.export_tb_btn.clicked.connect(lambda: self.run_export(export_trial_balance_excel))
        self.export_ledger_btn = QPushButton(tr('Excel دفتر حساب'))
        self.export_ledger_btn.clicked.connect(lambda: self.run_export(export_ledger_excel))
        self.export_inventory_btn = QPushButton(tr('Excel انبار'))
        self.export_inventory_btn.clicked.connect(lambda: self.run_export(export_inventory_excel))
        self.export_cash_btn = QPushButton(tr('Excel صندوق/بانک'))
        self.export_cash_btn.clicked.connect(lambda: self.run_export(export_cash_bank_excel))
        self.export_checks_btn = QPushButton(tr('Excel چک\u200cها'))
        self.export_checks_btn.clicked.connect(lambda: self.run_export(export_checks_excel))

        export_group = QGroupBox(tr('خروجی Excel'))
        export_grid = QGridLayout(export_group)
        for i, btn in enumerate([
            self.export_tb_btn, self.export_ledger_btn, self.export_inventory_btn,
            self.export_cash_btn, self.export_checks_btn
        ]):
            export_grid.addWidget(btn, i // 3, i % 3)

        self.print_invoice_id = QLineEdit()
        self.print_invoice_btn = QPushButton(tr('چاپ HTML فاکتور'))
        self.print_invoice_btn.clicked.connect(self.print_invoice)

        print_form = QFormLayout()
        print_form.addRow(tr('شناسه داخلی فاکتور'), self.print_invoice_id)
        print_form.addRow("", self.print_invoice_btn)

        print_group = QGroupBox(tr('چاپ فاکتور'))
        print_group.setLayout(print_form)

        self.audit_table = QTableWidget(0, 7)
        self.audit_table.setHorizontalHeaderLabels(["ID", tr('کاربر'), tr('نقش'), tr('عملیات'), tr('نوع'), tr('شناسه'), tr('زمان')])
        self.audit_table.setAlternatingRowColors(True)
        self.audit_table.setMinimumHeight(280)

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی مدیریت'))
        self.refresh_btn.clicked.connect(self.reload_all)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(120)

        top_grid = QGridLayout()
        top_grid.addWidget(user_group, 0, 0)
        top_grid.addWidget(pass_group, 0, 1)
        top_grid.addWidget(num_group, 1, 0)
        top_grid.addWidget(lock_group, 1, 1)
        top_grid.addWidget(print_group, 2, 0)
        top_grid.setColumnStretch(0, 1)
        top_grid.setColumnStretch(1, 1)

        content = QWidget()
        content.setMinimumWidth(1180)
        content_layout = QVBoxLayout(content)
        title = QLabel(tr('مدیریت کاربران، شماره\u200cگذاری و لاگ'))
        title.setObjectName("sectionTitle")
        hint = QLabel(tr('در مرحله ۱۳ ورود واقعی کاربر و مدیریت رمز عبور اضافه شده است.'))
        hint.setObjectName("mutedText")
        content_layout.addWidget(title)
        content_layout.addWidget(hint)
        content_layout.addLayout(top_grid)
        content_layout.addWidget(export_group)
        content_layout.addWidget(self.refresh_btn)
        content_layout.addWidget(QLabel(tr('لاگ تغییرات')))
        content_layout.addWidget(self.audit_table)
        content_layout.addWidget(QLabel(tr('پیام\u200cها')))
        content_layout.addWidget(self.log)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)

        layout = QVBoxLayout(self)
        layout.addWidget(scroll)

        self.reload_all()

    def append_log(self, text: str) -> None:
        self.log.append(text)

    def reload_all(self) -> None:
        self.load_users()
        self.load_numbering()
        self.load_audit()

    def load_users(self) -> None:
        current = self.user_combo.currentData()
        current_pass = self.password_user_combo.currentData() if hasattr(self, "password_user_combo") else None

        self.user_combo.blockSignals(True)
        self.password_user_combo.blockSignals(True)
        self.user_combo.clear()
        self.password_user_combo.clear()

        for user in list_users(True):
            label = f"{user['username']} - {user['display_name']} ({code_label(user['role'])})"
            self.user_combo.addItem(label, user["id"])
            self.password_user_combo.addItem(label, user["id"])

        if current:
            index = self.user_combo.findData(current)
            if index >= 0:
                self.user_combo.setCurrentIndex(index)
        if current_pass:
            index = self.password_user_combo.findData(current_pass)
            if index >= 0:
                self.password_user_combo.setCurrentIndex(index)

        self.user_combo.blockSignals(False)
        self.password_user_combo.blockSignals(False)

    def change_current_user(self) -> None:
        user_id = self.user_combo.currentData()
        if user_id:
            set_current_user(int(user_id))
            user = get_user(int(user_id))
            self.append_log(''.join([tr('کاربر فعال: '), f"{user['display_name']}", ' (', f"{code_label(user['role'])}", ')']))

    def add_user(self) -> None:
        try:
            user_id = create_user(
                self.new_username.text(),
                self.new_display_name.text(),
                self.new_role.currentData(),
                self.new_password.text(),
            )
            log_action("create", "user", user_id, {"username": self.new_username.text(), "role": self.new_role.currentData()})
            self.new_username.clear()
            self.new_display_name.clear()
            self.new_password.clear()
            self.reload_all()
            QMessageBox.information(self, tr('ثبت شد'), tr('کاربر ساخته شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def change_password(self) -> None:
        try:
            user_id = self.password_user_combo.currentData()
            if not user_id:
                raise ValueError(tr('کاربر انتخاب نشده است.'))
            set_user_password(int(user_id), self.password_new.text(), must_change_password=False)
            log_action("change_password", "user", int(user_id), {})
            self.password_new.clear()
            self.load_audit()
            QMessageBox.information(self, tr('ثبت شد'), tr('رمز عبور تغییر کرد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def load_numbering(self) -> None:
        current = self.num_entity.currentData()
        self.num_entity.blockSignals(True)
        self.num_entity.clear()
        for row in list_numbering_settings():
            self.num_entity.addItem(row["entity_type"], row["entity_type"])
        if current:
            index = self.num_entity.findData(current)
            if index >= 0:
                self.num_entity.setCurrentIndex(index)
        self.num_entity.blockSignals(False)
        self.load_numbering_selected()

    def load_numbering_selected(self) -> None:
        entity = self.num_entity.currentData()
        if not entity:
            return
        for row in list_numbering_settings():
            if row["entity_type"] == entity:
                self.num_prefix.setText(row["prefix"])
                self.num_next.setValue(int(row["next_number"]))
                self.num_padding.setValue(int(row["padding"]))
                self.num_preview.setText(preview_number(entity))
                return

    def save_numbering(self) -> None:
        try:
            entity = self.num_entity.currentData()
            update_numbering_setting(entity, self.num_prefix.text(), self.num_next.value(), self.num_padding.value())
            log_action("update", "numbering", None, {"entity": entity})
            self.load_numbering()
            QMessageBox.information(self, tr('ذخیره شد'), tr('تنظیم شماره\u200cگذاری ذخیره شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def lock_selected_journal(self) -> None:
        try:
            header_id = int(self.journal_id_to_lock.text().strip())
            lock_journal(header_id)
            self.load_audit()
            QMessageBox.information(self, tr('قفل شد'), tr('سند قفل شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def run_export(self, func) -> None:
        try:
            path = func()
            self.append_log(''.join([tr('خروجی ساخته شد: '), f'{path}']))
            QMessageBox.information(self, tr('انجام شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
            self.load_audit()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def print_invoice(self) -> None:
        try:
            invoice_id = int(self.print_invoice_id.text().strip())
            path = create_invoice_print_html(invoice_id)
            self.append_log(''.join([tr('فایل چاپ ساخته شد: '), f'{path}']))
            QMessageBox.information(self, tr('انجام شد'), ''.join([tr('فایل HTML ساخته شد:\n'), f'{path}']))
            self.load_audit()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def load_audit(self) -> None:
        rows = list_audit_trail(300)
        self.audit_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            values = [
                row["id"],
                row.get("display_name") or row.get("username") or "-",
                code_label(row.get("role") or "-"),
                row["action"],
                row["entity_type"],
                row.get("entity_id") or "",
                row["created_at"],
            ]
            for c, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.audit_table.setItem(r, c, item)
        self.audit_table.resizeColumnsToContents()
