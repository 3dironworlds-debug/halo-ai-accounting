from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem, QGroupBox, QMessageBox
from PySide6.QtCore import Qt

from app.accounting.pos_shift import daily_pos_sales_report, export_daily_pos_sales_csv
from app.core.money import format_money
from app.ui.layout_utils import make_scroll_page


class DailyPOSSalesPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.date_text = QLineEdit("1405/01/01")
        self.load_btn = QPushButton(tr('نمایش گزارش'))
        self.load_btn.clicked.connect(self.load_report)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("sectionTitle")

        self.sales_table = QTableWidget(0, 6)
        self.sales_table.setHorizontalHeaderLabels([tr('شماره فاکتور'), tr('تاریخ'), tr('زمان ثبت'), tr('مشتری'), tr('مبلغ'), tr('وضعیت')])
        self.sales_table.setAlternatingRowColors(True)
        self.sales_table.setMinimumHeight(300)

        self.receipts_table = QTableWidget(0, 6)
        self.receipts_table.setHorizontalHeaderLabels([tr('شماره دریافت'), tr('تاریخ'), tr('زمان ثبت'), tr('صندوق/بانک'), tr('مبلغ'), tr('وضعیت')])
        self.receipts_table.setAlternatingRowColors(True)
        self.receipts_table.setMinimumHeight(240)

        outer, content_layout = make_scroll_page(
            tr('فروش روزانه POS'),
            tr('گزارش روزانه فروش سریع و دریافت\u200cهای مرتبط با POS.'),
            min_width=1200,
        )

        top = QHBoxLayout()
        top.addWidget(QLabel(tr('تاریخ')))
        top.addWidget(self.date_text)
        top.addWidget(self.load_btn)
        top.addWidget(self.export_btn)
        top.addStretch()

        sales_group = QGroupBox(tr('فاکتورهای POS'))
        sales_layout = QVBoxLayout(sales_group)
        sales_layout.addWidget(self.sales_table)

        receipts_group = QGroupBox(tr('دریافت\u200cهای POS'))
        receipts_layout = QVBoxLayout(receipts_group)
        receipts_layout.addWidget(self.receipts_table)

        content_layout.addLayout(top)
        content_layout.addWidget(self.summary_label)
        content_layout.addWidget(sales_group)
        content_layout.addWidget(receipts_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_report()

    def load_report(self) -> None:
        report = daily_pos_sales_report(self.date_text.text())
        self.summary_label.setText(
            ''.join([tr('تعداد فاکتور: '), f"{report['sales_count']}", tr(' | جمع فروش: '), f"{format_money(report['total_sales'])}", tr(' | تعداد دریافت: '), f"{report['receipt_count']}", tr(' | جمع دریافت: '), f"{format_money(report['total_receipts'])}"])
        )

        sales = report["sales"]
        self.sales_table.setRowCount(len(sales))
        for r, row in enumerate(sales):
            vals = [row["invoice_no"], row["invoice_date"], row["created_at"], row["party_name"], format_money(row["total_net"]), row["status"]]
            for c, value in enumerate(vals):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c != 3 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.sales_table.setItem(r, c, item)
        self.sales_table.resizeColumnsToContents()

        receipts = report["receipts"]
        self.receipts_table.setRowCount(len(receipts))
        for r, row in enumerate(receipts):
            vals = [row["rp_no"], row["rp_date"], row["created_at"], row["cash_bank_title"], format_money(row["amount"]), row["status"]]
            for c, value in enumerate(vals):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c != 3 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.receipts_table.setItem(r, c, item)
        self.receipts_table.resizeColumnsToContents()

    def export_csv(self) -> None:
        try:
            path = export_daily_pos_sales_csv(self.date_text.text())
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
