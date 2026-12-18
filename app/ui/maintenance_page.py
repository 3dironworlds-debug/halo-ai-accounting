from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QVBoxLayout, QLabel, QPushButton, QTextEdit, QGroupBox,
    QGridLayout, QFileDialog, QMessageBox
)

from app.config import DB_PATH, DATA_DIR
from app.core.maintenance import (
    export_trial_balance_csv,
    export_ledger_csv,
    export_inventory_csv,
    export_cash_bank_csv,
    export_checks_csv,
    create_database_backup,
    restore_database_backup,
)
from app.ui.layout_utils import make_scroll_page


class MaintenancePage(QWidget := __import__("PySide6.QtWidgets").QtWidgets.QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(180)

        self.export_tb_btn = QPushButton(tr('خروجی CSV تراز آزمایشی'))
        self.export_tb_btn.clicked.connect(lambda: self.run_export(export_trial_balance_csv))
        self.export_ledger_btn = QPushButton(tr('خروجی CSV دفتر حساب'))
        self.export_ledger_btn.clicked.connect(lambda: self.run_export(export_ledger_csv))
        self.export_inventory_btn = QPushButton(tr('خروجی CSV موجودی انبار'))
        self.export_inventory_btn.clicked.connect(lambda: self.run_export(export_inventory_csv))
        self.export_cash_btn = QPushButton(tr('خروجی CSV صندوق و بانک'))
        self.export_cash_btn.clicked.connect(lambda: self.run_export(export_cash_bank_csv))
        self.export_checks_btn = QPushButton(tr('خروجی CSV چک\u200cها'))
        self.export_checks_btn.clicked.connect(lambda: self.run_export(export_checks_csv))

        self.backup_btn = QPushButton(tr('ساخت بکاپ دیتابیس'))
        self.backup_btn.setObjectName("successButton")
        self.backup_btn.clicked.connect(self.backup_database)

        self.restore_btn = QPushButton(tr('ریستور دیتابیس از فایل بکاپ'))
        self.restore_btn.setObjectName("dangerButton")
        self.restore_btn.clicked.connect(self.restore_database)

        outer, content_layout = make_scroll_page(
            tr('نگهداری، خروجی و بکاپ'),
            tr('خروجی گرفتن، بکاپ و ریستور دیتابیس در این بخش انجام می\u200cشود.'),
            min_width=900,
        )

        path_group = QGroupBox(tr('مسیرها'))
        path_layout = QVBoxLayout(path_group)
        path_layout.addWidget(QLabel(''.join([tr('مسیر دیتابیس: '), f'{DB_PATH}'])))
        path_layout.addWidget(QLabel(''.join([tr('مسیر داده\u200cها: '), f'{DATA_DIR}'])))

        export_group = QGroupBox(tr('خروجی گزارش\u200cها'))
        grid = QGridLayout(export_group)
        buttons = [
            self.export_tb_btn,
            self.export_ledger_btn,
            self.export_inventory_btn,
            self.export_cash_btn,
            self.export_checks_btn,
        ]
        for i, btn in enumerate(buttons):
            grid.addWidget(btn, i // 3, i % 3)

        backup_group = QGroupBox(tr('بکاپ و ریستور'))
        backup_layout = QGridLayout(backup_group)
        backup_layout.addWidget(self.backup_btn, 0, 0)
        backup_layout.addWidget(self.restore_btn, 0, 1)

        log_group = QGroupBox(tr('گزارش عملیات'))
        log_layout = QVBoxLayout(log_group)
        log_layout.addWidget(self.log)

        content_layout.addWidget(path_group)
        content_layout.addWidget(export_group)
        content_layout.addWidget(backup_group)
        content_layout.addWidget(log_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

    def append_log(self, text: str) -> None:
        self.log.append(text)

    def run_export(self, func) -> None:
        try:
            path = func()
            self.append_log(''.join([tr('خروجی ساخته شد: '), f'{path}']))
            QMessageBox.information(self, tr('انجام شد'), ''.join([tr('فایل خروجی ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def backup_database(self) -> None:
        try:
            path = create_database_backup()
            self.append_log(''.join([tr('بکاپ ساخته شد: '), f'{path}']))
            QMessageBox.information(self, tr('بکاپ ساخته شد'), ''.join([tr('فایل بکاپ:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def restore_database(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr('انتخاب فایل بکاپ'), str(DATA_DIR), "SQLite DB (*.db);;All Files (*.*)")
        if not path:
            return

        reply = QMessageBox.question(
            self,
            tr('تأیید ریستور'),
            tr('ریستور دیتابیس، دیتابیس فعلی را جایگزین می\u200cکند. قبل از ریستور یک بکاپ ایمنی ساخته می\u200cشود. ادامه می\u200cدهید؟'),
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            restored = restore_database_backup(path)
            self.append_log(''.join([tr('دیتابیس ریستور شد: '), f'{restored}']))
            QMessageBox.information(self, tr('انجام شد'), tr('دیتابیس ریستور شد. برنامه را ببندید و دوباره اجرا کنید.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
