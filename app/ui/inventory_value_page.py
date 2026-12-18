from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QGroupBox, QMessageBox
from PySide6.QtCore import Qt

from app.accounting.costing import weighted_average_inventory_value, export_inventory_value_csv
from app.core.money import format_money
from app.ui.layout_utils import make_scroll_page


class InventoryValuePage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.total_label = QLabel("")
        self.total_label.setObjectName("sectionTitle")

        self.table = QTableWidget(0, 10)
        self.table.setHorizontalHeaderLabels([
            "ID", tr('کد کالا'), tr('عنوان کالا'), tr('واحد'), tr('نوع'),
            tr('ورودی'), tr('خروجی'), tr('مانده'), tr('میانگین بها'), tr('ارزش موجودی')
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)

        outer, content_layout = make_scroll_page(
            tr('ارزش ریالی موجودی'),
            tr('محاسبه ارزش موجودی بر اساس میانگین موزون. این گزارش برای نسخه تجاری بسیار مهم است.'),
            min_width=1250,
        )

        top = QHBoxLayout()
        top.addWidget(self.refresh_btn)
        top.addWidget(self.export_btn)
        top.addStretch()

        group = QGroupBox(tr('موجودی و ارزش ریالی'))
        group_layout = QVBoxLayout(group)
        group_layout.addLayout(top)
        group_layout.addWidget(self.total_label)
        group_layout.addWidget(self.table)

        content_layout.addWidget(group)
        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        rows = weighted_average_inventory_value()
        total_value = sum(float(r["inventory_value"] or 0) for r in rows)
        self.total_label.setText(''.join([tr('جمع ارزش ریالی موجودی: '), f'{format_money(total_value)}']))

        self.table.setRowCount(len(rows))
        keys = [
            "product_id", "product_code", "product_title", "unit", "item_type",
            "quantity_in", "quantity_out", "quantity_balance", "average_cost", "inventory_value"
        ]

        for r, row in enumerate(rows):
            for c, key in enumerate(keys):
                value = row.get(key, "")
                if key in {"average_cost", "inventory_value"}:
                    value = format_money(value or 0)
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if key != "product_title" else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)

        self.table.resizeColumnsToContents()

    def export_csv(self) -> None:
        try:
            path = export_inventory_value_csv()
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
