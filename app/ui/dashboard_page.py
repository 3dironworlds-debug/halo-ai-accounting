from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt
from app.accounting.journal import trial_balance
from app.core.money import format_money


class DashboardPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)
        top = QHBoxLayout(); top.addWidget(self.refresh_btn); top.addStretch(); top.addWidget(QLabel(tr('داشبورد و تراز آزمایشی')))
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([tr('کد'), tr('عنوان'), tr('نوع'), tr('بدهکار'), tr('بستانکار'), tr('مانده')])
        layout = QVBoxLayout(self); layout.addLayout(top); layout.addWidget(self.table)
        self.load_data()

    def load_data(self) -> None:
        rows = trial_balance(); self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            vals = [row["code"], row["title"], row["account_type"], format_money(row["debit"]), format_money(row["credit"]), format_money(row["balance"])]
            for c, val in enumerate(vals):
                item = QTableWidgetItem(str(val)); item.setTextAlignment(Qt.AlignCenter if c != 1 else Qt.AlignRight | Qt.AlignVCenter); self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()
