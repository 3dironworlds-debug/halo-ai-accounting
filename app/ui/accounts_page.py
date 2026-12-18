from __future__ import annotations
from app.i18n import code_label, populate_code_combo, tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QLineEdit, QComboBox, QSpinBox, QMessageBox, QGroupBox,
    QGridLayout, QScrollArea
)
from PySide6.QtCore import Qt
from app.accounting.accounts import list_accounts, create_account, update_account, deactivate_account


class AccountsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.selected_account_id: int | None = None

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["ID", tr('کد'), tr('عنوان'), tr('نوع'), tr('سطح'), tr('کد والد'), tr('فعال')])
        self.table.setColumnHidden(0, True)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setMinimumHeight(260)
        self.table.itemSelectionChanged.connect(self.load_selected_to_form)

        self.code = QLineEdit()
        self.title = QLineEdit()
        self.account_type = QComboBox()
        populate_code_combo(self.account_type, ["asset", "liability", "equity", "revenue", "expense"])
        self.level = QSpinBox()
        self.level.setRange(1, 9)
        self.level.setValue(3)
        self.parent_code = QLineEdit()

        form_group = QGroupBox(tr('اطلاعات حساب'))
        grid = QGridLayout(form_group)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)

        fields = [
            (tr('کد حساب'), self.code),
            (tr('عنوان'), self.title),
            (tr('نوع'), self.account_type),
            (tr('سطح'), self.level),
            (tr('کد والد'), self.parent_code),
        ]
        positions = [(0,0), (0,1), (0,2), (2,0), (2,1)]
        for (label, widget), (row, col) in zip(fields, positions):
            l = QLabel(label)
            l.setObjectName("mutedText")
            grid.addWidget(l, row, col)
            grid.addWidget(widget, row + 1, col)
        for col in range(3):
            grid.setColumnStretch(col, 1)

        self.add_btn = QPushButton(tr('ثبت حساب جدید'))
        self.add_btn.setObjectName("successButton")
        self.add_btn.clicked.connect(self.add_account)

        self.update_btn = QPushButton(tr('ویرایش انتخاب\u200cشده'))
        self.update_btn.clicked.connect(self.update_selected)

        self.deactivate_btn = QPushButton(tr('غیرفعال\u200cسازی انتخاب\u200cشده'))
        self.deactivate_btn.setObjectName("dangerButton")
        self.deactivate_btn.clicked.connect(self.deactivate_selected)

        self.clear_btn = QPushButton(tr('پاک کردن فرم'))
        self.clear_btn.clicked.connect(self.clear_form)

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        action_row = QHBoxLayout()
        for btn in [self.add_btn, self.update_btn, self.deactivate_btn, self.clear_btn, self.refresh_btn]:
            action_row.addWidget(btn)
        action_row.addStretch()

        table_group = QGroupBox(tr('لیست حساب\u200cها'))
        table_layout = QVBoxLayout(table_group)
        table_layout.addWidget(self.table)

        content = QWidget()
        content.setMinimumWidth(1180)
        content_layout = QVBoxLayout(content)
        title = QLabel(tr('کدینگ حساب\u200cها'))
        title.setObjectName("sectionTitle")
        hint = QLabel(tr('حساب\u200cها حذف فیزیکی نمی\u200cشوند. برای حفظ سوابق، غیرفعال\u200cسازی کنترل\u200cشده انجام می\u200cشود.'))
        hint.setObjectName("mutedText")
        content_layout.addWidget(title)
        content_layout.addWidget(hint)
        content_layout.addWidget(form_group)
        content_layout.addLayout(action_row)
        content_layout.addWidget(table_group)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        layout = QVBoxLayout(self)
        layout.addWidget(scroll)
        self.load_data()

    def load_selected_to_form(self):
        row = self.table.currentRow()
        if row < 0:
            return
        self.selected_account_id = int(self.table.item(row, 0).text())
        self.code.setText(self.table.item(row, 1).text())
        self.title.setText(self.table.item(row, 2).text())
        self.account_type.setCurrentIndex(self.account_type.findData(self.table.item(row, 3).data(Qt.ItemDataRole.UserRole)))
        self.level.setValue(int(self.table.item(row, 4).text()))
        self.parent_code.setText(self.table.item(row, 5).text())

    def load_data(self):
        rows = list_accounts()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            vals = [
                row["id"], row["code"], row["title"], row["account_type"], row["level"],
                row.get("parent_code") or "", tr('بله') if row["is_active"] else tr('خیر')
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(code_label(v) if c == 3 else str(v))
                if c == 3:
                    item.setData(Qt.ItemDataRole.UserRole, v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c != 2 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()

    def clear_form(self):
        self.selected_account_id = None
        self.code.clear()
        self.title.clear()
        self.parent_code.clear()
        self.level.setValue(3)

    def add_account(self):
        try:
            create_account(self.code.text(), self.title.text(), self.account_type.currentData(), self.level.value(), self.parent_code.text().strip() or None)
            self.clear_form()
            self.load_data()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def update_selected(self):
        if not self.selected_account_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک حساب را از جدول انتخاب کن.'))
            return
        try:
            update_account(
                self.selected_account_id, self.code.text(), self.title.text(),
                self.account_type.currentData(), self.level.value(),
                self.parent_code.text().strip() or None, is_active=True
            )
            self.load_data()
            QMessageBox.information(self, tr('ویرایش شد'), tr('حساب انتخاب\u200cشده ویرایش شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def deactivate_selected(self):
        if not self.selected_account_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک حساب را از جدول انتخاب کن.'))
            return
        try:
            deactivate_account(self.selected_account_id)
            self.load_data()
            QMessageBox.information(self, tr('غیرفعال شد'), tr('حساب انتخاب\u200cشده غیرفعال شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
