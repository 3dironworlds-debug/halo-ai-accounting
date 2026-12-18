from __future__ import annotations
from app.i18n import code_label, populate_code_combo, tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QLineEdit, QComboBox, QMessageBox, QGroupBox,
    QGridLayout, QScrollArea
)
from PySide6.QtCore import Qt
from app.accounting.parties import list_parties, create_party, update_party, deactivate_party
from app.core.money import parse_float, format_money


class PartiesPage(QWidget):
    def __init__(self):
        super().__init__()
        self.selected_party_id: int | None = None

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(["ID", tr('کد'), tr('نام'), tr('نوع'), tr('تلفن'), tr('موبایل'), tr('شناسه ملی'), tr('سقف اعتبار'), tr('فعال')])
        self.table.setColumnHidden(0, True)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setMinimumHeight(260)
        self.table.itemSelectionChanged.connect(self.load_selected_to_form)

        self.code = QLineEdit()
        self.name = QLineEdit()
        self.party_type = QComboBox()
        populate_code_combo(self.party_type, ["customer", "vendor", "employee", "general"])
        self.phone = QLineEdit()
        self.mobile = QLineEdit()
        self.national_id = QLineEdit()
        self.economic_code = QLineEdit()
        self.credit_limit = QLineEdit("0")
        self.address = QLineEdit()

        form_group = QGroupBox(tr('اطلاعات شخص'))
        grid = QGridLayout(form_group)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)

        fields = [
            (tr('کد'), self.code),
            (tr('نام'), self.name),
            (tr('نوع'), self.party_type),
            (tr('تلفن'), self.phone),
            (tr('موبایل'), self.mobile),
            (tr('شناسه ملی'), self.national_id),
            (tr('کد اقتصادی'), self.economic_code),
            (tr('سقف اعتبار'), self.credit_limit),
            (tr('آدرس'), self.address),
        ]
        positions = [(0,0), (0,1), (0,2), (2,0), (2,1), (2,2), (4,0), (4,1), (4,2)]
        for (label, widget), (row, col) in zip(fields, positions):
            l = QLabel(label)
            l.setObjectName("mutedText")
            grid.addWidget(l, row, col)
            grid.addWidget(widget, row + 1, col)
        for col in range(3):
            grid.setColumnStretch(col, 1)

        self.add_btn = QPushButton(tr('ثبت شخص جدید'))
        self.add_btn.setObjectName("successButton")
        self.add_btn.clicked.connect(self.add_party)

        self.update_btn = QPushButton(tr('ویرایش شخص انتخاب\u200cشده'))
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

        table_group = QGroupBox(tr('لیست اشخاص'))
        table_layout = QVBoxLayout(table_group)
        table_layout.addWidget(self.table)

        content = QWidget()
        content.setMinimumWidth(1180)
        content_layout = QVBoxLayout(content)
        title = QLabel(tr('اشخاص'))
        title.setObjectName("sectionTitle")
        hint = QLabel(tr('برای ویرایش، یک ردیف را از جدول انتخاب کن. حذف فیزیکی انجام نمی\u200cشود و رکورد غیرفعال می\u200cشود.'))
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
        self.selected_party_id = int(self.table.item(row, 0).text())
        self.code.setText(self.table.item(row, 1).text())
        self.name.setText(self.table.item(row, 2).text())
        self.party_type.setCurrentIndex(self.party_type.findData(self.table.item(row, 3).data(Qt.ItemDataRole.UserRole)))
        self.phone.setText(self.table.item(row, 4).text())
        self.mobile.setText(self.table.item(row, 5).text())
        self.national_id.setText(self.table.item(row, 6).text())
        self.credit_limit.setText(self.table.item(row, 7).text().replace(",", ""))
        # address/economic_code are not in table; kept blank unless user edits them.
        self.economic_code.clear()
        self.address.clear()

    def load_data(self):
        rows = list_parties()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            vals = [
                row["id"], row["code"], row["name"], row["party_type"], row.get("phone") or "",
                row.get("mobile") or "", row.get("national_id") or "",
                format_money(row["credit_limit"]), tr('بله') if row["is_active"] else tr('خیر')
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(code_label(v) if c == 3 else str(v))
                if c == 3:
                    item.setData(Qt.ItemDataRole.UserRole, v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c != 2 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()

    def clear_form(self):
        self.selected_party_id = None
        for w in [self.code, self.name, self.phone, self.mobile, self.national_id, self.economic_code, self.address]:
            w.clear()
        self.credit_limit.setText("0")

    def add_party(self):
        try:
            create_party(
                self.code.text(), self.name.text(), self.party_type.currentData(),
                phone=self.phone.text(), mobile=self.mobile.text(),
                national_id=self.national_id.text(), economic_code=self.economic_code.text(),
                credit_limit=parse_float(self.credit_limit.text()), address=self.address.text()
            )
            self.clear_form()
            self.load_data()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def update_selected(self):
        if not self.selected_party_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک شخص را از جدول انتخاب کن.'))
            return
        try:
            update_party(
                self.selected_party_id, self.code.text(), self.name.text(), self.party_type.currentData(),
                phone=self.phone.text(), mobile=self.mobile.text(), national_id=self.national_id.text(),
                economic_code=self.economic_code.text(), credit_limit=parse_float(self.credit_limit.text()),
                address=self.address.text(), is_active=True
            )
            self.load_data()
            QMessageBox.information(self, tr('ویرایش شد'), tr('شخص انتخاب\u200cشده ویرایش شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def deactivate_selected(self):
        if not self.selected_party_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک شخص را از جدول انتخاب کن.'))
            return
        try:
            deactivate_party(self.selected_party_id)
            self.load_data()
            QMessageBox.information(self, tr('غیرفعال شد'), tr('شخص انتخاب\u200cشده غیرفعال شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
