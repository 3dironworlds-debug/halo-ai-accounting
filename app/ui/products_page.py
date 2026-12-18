from __future__ import annotations
from app.i18n import code_label, populate_code_combo, tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QLineEdit, QComboBox, QCheckBox, QMessageBox, QGroupBox,
    QGridLayout, QScrollArea
)
from PySide6.QtCore import Qt
from app.accounting.products import list_products, create_product, update_product, deactivate_product
from app.core.money import parse_float, format_money


class ProductsPage(QWidget):
    def __init__(self):
        super().__init__()
        self.selected_product_id: int | None = None

        self.table = QTableWidget(0, 13)
        self.table.setHorizontalHeaderLabels([
            "ID", tr('کد'), tr('عنوان'), tr('نوع'), tr('واحد'), tr('قیمت فروش'), tr('قیمت خرید'),
            tr('بارکد'), tr('محل'), tr('حداقل'), tr('نقطه سفارش'), tr('کنترل موجودی'), tr('فعال')
        ])
        self.table.setColumnHidden(0, True)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setMinimumHeight(280)
        self.table.itemSelectionChanged.connect(self.load_selected_to_form)

        self.code = QLineEdit()
        self.title = QLineEdit()
        self.item_type = QComboBox()
        populate_code_combo(self.item_type, ["goods", "service"])
        self.unit = QLineEdit(tr('عدد'))
        self.sale_price = QLineEdit("0")
        self.purchase_price = QLineEdit("0")
        self.barcode = QLineEdit()
        self.barcode.setPlaceholderText(tr('اختیاری'))
        self.storage_location = QLineEdit()
        self.storage_location.setPlaceholderText(tr('مثلاً قفسه A-1'))
        self.min_stock = QLineEdit("0")
        self.reorder_point = QLineEdit("0")
        self.stock_tracking = QCheckBox()
        self.stock_tracking.setChecked(True)

        form_group = QGroupBox(tr('اطلاعات کالا/خدمت'))
        grid = QGridLayout(form_group)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)

        fields = [
            (tr('کد'), self.code),
            (tr('عنوان'), self.title),
            (tr('نوع'), self.item_type),
            (tr('واحد'), self.unit),
            (tr('قیمت فروش'), self.sale_price),
            (tr('قیمت خرید'), self.purchase_price),
            (tr('بارکد'), self.barcode),
            (tr('محل نگهداری'), self.storage_location),
            (tr('حداقل موجودی'), self.min_stock),
            (tr('نقطه سفارش'), self.reorder_point),
        ]
        positions = [
            (0,0), (0,1), (0,2),
            (2,0), (2,1), (2,2),
            (4,0), (4,1), (4,2),
            (6,0),
        ]
        for (label, widget), (row, col) in zip(fields, positions):
            l = QLabel(label)
            l.setObjectName("mutedText")
            grid.addWidget(l, row, col)
            grid.addWidget(widget, row + 1, col)

        st_label = QLabel(tr('کنترل موجودی'))
        st_label.setObjectName("mutedText")
        grid.addWidget(st_label, 6, 1)
        grid.addWidget(self.stock_tracking, 7, 1)

        for col in range(3):
            grid.setColumnStretch(col, 1)

        self.add_btn = QPushButton(tr('ثبت کالا/خدمت جدید'))
        self.add_btn.setObjectName("successButton")
        self.add_btn.clicked.connect(self.add_product)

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

        table_group = QGroupBox(tr('لیست کالا و خدمات'))
        table_layout = QVBoxLayout(table_group)
        table_layout.addWidget(self.table)

        content = QWidget()
        content.setMinimumWidth(1300)
        content_layout = QVBoxLayout(content)
        title = QLabel(tr('کالا و خدمات'))
        title.setObjectName("sectionTitle")
        hint = QLabel(tr('در مرحله ۲۰ فیلدهای بارکد، محل نگهداری، حداقل موجودی و نقطه سفارش اضافه شده\u200cاند.'))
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
        self.selected_product_id = int(self.table.item(row, 0).text())
        self.code.setText(self.table.item(row, 1).text())
        self.title.setText(self.table.item(row, 2).text())
        self.item_type.setCurrentIndex(self.item_type.findData(self.table.item(row, 3).data(Qt.ItemDataRole.UserRole)))
        self.unit.setText(self.table.item(row, 4).text())
        self.sale_price.setText(self.table.item(row, 5).text().replace(",", ""))
        self.purchase_price.setText(self.table.item(row, 6).text().replace(",", ""))
        self.barcode.setText(self.table.item(row, 7).text())
        self.storage_location.setText(self.table.item(row, 8).text())
        self.min_stock.setText(self.table.item(row, 9).text().replace(",", ""))
        self.reorder_point.setText(self.table.item(row, 10).text().replace(",", ""))
        self.stock_tracking.setChecked(self.table.item(row, 11).text() == tr('بله'))

    def load_data(self):
        rows = list_products()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            vals = [
                row["id"], row["code"], row["title"], row["item_type"], row["unit"],
                format_money(row["sale_price"]), format_money(row["purchase_price"]),
                row.get("barcode") or "", row.get("storage_location") or "",
                format_money(row.get("min_stock") or 0), format_money(row.get("reorder_point") or 0),
                tr('بله') if row["stock_tracking"] else tr('خیر'), tr('بله') if row["is_active"] else tr('خیر')
            ]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(code_label(v) if c == 3 else str(v))
                if c == 3:
                    item.setData(Qt.ItemDataRole.UserRole, v)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c != 2 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()

    def clear_form(self):
        self.selected_product_id = None
        self.code.clear()
        self.title.clear()
        self.unit.setText(tr('عدد'))
        self.sale_price.setText("0")
        self.purchase_price.setText("0")
        self.barcode.clear()
        self.storage_location.clear()
        self.min_stock.setText("0")
        self.reorder_point.setText("0")
        self.stock_tracking.setChecked(True)

    def add_product(self):
        try:
            create_product(
                self.code.text(), self.title.text(), self.item_type.currentData(),
                self.unit.text(), parse_float(self.sale_price.text()),
                parse_float(self.purchase_price.text()), self.stock_tracking.isChecked(),
                barcode=self.barcode.text(),
                storage_location=self.storage_location.text(),
                min_stock=parse_float(self.min_stock.text()),
                reorder_point=parse_float(self.reorder_point.text()),
            )
            self.clear_form()
            self.load_data()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def update_selected(self):
        if not self.selected_product_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک کالا/خدمت را از جدول انتخاب کن.'))
            return
        try:
            update_product(
                self.selected_product_id, self.code.text(), self.title.text(),
                self.item_type.currentData(), self.unit.text(), parse_float(self.sale_price.text()),
                parse_float(self.purchase_price.text()), self.stock_tracking.isChecked(), is_active=True,
                barcode=self.barcode.text(),
                storage_location=self.storage_location.text(),
                min_stock=parse_float(self.min_stock.text()),
                reorder_point=parse_float(self.reorder_point.text()),
            )
            self.load_data()
            QMessageBox.information(self, tr('ویرایش شد'), tr('کالا/خدمت انتخاب\u200cشده ویرایش شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def deactivate_selected(self):
        if not self.selected_product_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک کالا/خدمت را از جدول انتخاب کن.'))
            return
        try:
            deactivate_product(self.selected_product_id)
            self.load_data()
            QMessageBox.information(self, tr('غیرفعال شد'), tr('کالا/خدمت انتخاب\u200cشده غیرفعال شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
