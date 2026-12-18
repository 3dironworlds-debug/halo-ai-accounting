from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QHBoxLayout, QGroupBox, QFormLayout, QComboBox, QLineEdit, QMessageBox
from PySide6.QtCore import Qt
from app.accounting.inventory import inventory_balance, list_warehouses, add_inventory_entry
from app.accounting.products import list_products
from app.core.money import parse_float
from app.ui.helpers import set_combo_items, current_combo_id


class InventoryPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.date = QLineEdit("1405/01/01"); self.warehouse_combo = QComboBox(); self.product_combo = QComboBox(); self.qty = QLineEdit("0"); self.cost = QLineEdit("0"); self.desc = QLineEdit(tr('موجودی اولیه'))
        form = QFormLayout(); form.addRow(tr('تاریخ'), self.date); form.addRow(tr('انبار'), self.warehouse_combo); form.addRow(tr('کالا'), self.product_combo); form.addRow(tr('مقدار ورود'), self.qty); form.addRow(tr('بهای واحد'), self.cost); form.addRow(tr('شرح'), self.desc)
        group = QGroupBox(tr('ثبت موجودی اولیه / ورود دستی')); group.setLayout(form)
        self.add_btn = QPushButton(tr('ثبت ورود انبار')); self.add_btn.setObjectName("successButton"); self.add_btn.clicked.connect(self.add_entry)
        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی')); self.refresh_btn.clicked.connect(self.load_data)
        self.table = QTableWidget(0, 8); self.table.setHorizontalHeaderLabels([tr('کد انبار'), tr('نام انبار'), tr('کد کالا'), tr('نام کالا'), tr('واحد'), tr('ورودی'), tr('خروجی'), tr('مانده')])
        buttons = QHBoxLayout(); buttons.addWidget(self.add_btn); buttons.addWidget(self.refresh_btn); buttons.addStretch()
        layout = QVBoxLayout(self); layout.addWidget(QLabel(tr('انبار'))); layout.addWidget(group); layout.addLayout(buttons); layout.addWidget(self.table)
        self.load_base(); self.load_data()

    def load_base(self):
        set_combo_items(self.warehouse_combo, list_warehouses(True), ("code", "title"), kind="warehouse")
        products = [p for p in list_products(True) if p["stock_tracking"]]
        set_combo_items(self.product_combo, products, ("code", "title"))

    def add_entry(self):
        try:
            wid = current_combo_id(self.warehouse_combo); pid = current_combo_id(self.product_combo)
            if wid is None or pid is None: raise ValueError(tr('انبار و کالا باید انتخاب شوند.'))
            add_inventory_entry(self.date.text(), wid, pid, parse_float(self.qty.text()), parse_float(self.cost.text()), self.desc.text())
            self.qty.setText("0"); self.load_data()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def load_data(self):
        rows = inventory_balance(); self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            vals = [row["warehouse_code"], row["warehouse_title"], row["product_code"], row["product_title"], row["unit"], row["quantity_in"], row["quantity_out"], row["balance"]]
            for c, val in enumerate(vals):
                item = QTableWidgetItem(str(val)); item.setTextAlignment(Qt.AlignCenter if c not in (1,3) else Qt.AlignRight | Qt.AlignVCenter); self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()
