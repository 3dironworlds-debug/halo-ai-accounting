from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QGroupBox, QMessageBox
from PySide6.QtCore import Qt

from app.accounting.inventory_controls import low_stock_report, export_low_stock_csv
from app.core.money import format_money
from app.ui.layout_utils import make_scroll_page


STATUS_LABELS = {
    "below_minimum": tr('زیر حداقل موجودی'),
    "reorder": tr('رسیده به نقطه سفارش'),
    "normal": tr('عادی'),
}


class StockAlertsPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("sectionTitle")

        self.table = QTableWidget(0, 14)
        self.table.setHorizontalHeaderLabels([
            tr('انبار'), tr('نام انبار'), tr('کد کالا'), tr('عنوان کالا'), tr('واحد'),
            tr('بارکد'), tr('محل'), tr('حداقل'), tr('نقطه سفارش'), tr('مانده'),
            tr('وضعیت'), tr('کمبود'), tr('پیشنهاد سفارش'), "ID"
        ])
        self.table.setColumnHidden(13, True)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)

        outer, content_layout = make_scroll_page(
            tr('هشدار موجودی'),
            tr('کالاهای زیر حداقل موجودی یا رسیده به نقطه سفارش. این گزارش برای نسخه فروشگاهی و انبارداری ضروری است.'),
            min_width=1350,
        )

        top = QHBoxLayout()
        top.addWidget(self.refresh_btn)
        top.addWidget(self.export_btn)
        top.addStretch()

        group = QGroupBox(tr('کالاهای کم\u200cموجود و نیازمند سفارش'))
        group_layout = QVBoxLayout(group)
        group_layout.addLayout(top)
        group_layout.addWidget(self.summary_label)
        group_layout.addWidget(self.table)

        content_layout.addWidget(group)
        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        rows = low_stock_report()
        below_min = sum(1 for r in rows if r["status"] == "below_minimum")
        reorder = sum(1 for r in rows if r["status"] == "reorder")
        self.summary_label.setText(''.join([tr('تعداد هشدارها: '), f'{len(rows)}', tr(' | زیر حداقل: '), f'{below_min}', tr(' | نقطه سفارش: '), f'{reorder}']))

        self.table.setRowCount(len(rows))
        keys = [
            "warehouse_code", "warehouse_title", "product_code", "product_title", "unit",
            "barcode", "storage_location", "min_stock", "reorder_point", "balance",
            "status", "shortage", "suggested_order", "product_id",
        ]

        for r, row in enumerate(rows):
            for c, key in enumerate(keys):
                value = row.get(key, "")
                if key in {"min_stock", "reorder_point", "balance", "shortage", "suggested_order"}:
                    value = format_money(value or 0)
                elif key == "status":
                    value = STATUS_LABELS.get(str(value), str(value))
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if key != "product_title" else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)

        self.table.resizeColumnsToContents()

    def export_csv(self) -> None:
        try:
            path = export_low_stock_csv()
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
