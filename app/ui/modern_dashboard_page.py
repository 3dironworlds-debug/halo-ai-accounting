from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction, default_label, code_label

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout,
    QPushButton, QTableWidget, QTableWidgetItem
)
from PySide6.QtCore import Qt

from app.accounting.journal import trial_balance, profit_loss
from app.accounting.inventory import inventory_balance
from app.accounting.cashbank import cash_bank_balance
from app.accounting.checks import check_summary
from app.core.money import format_money


class MetricCard(QFrame):
    def __init__(self, title: str, value: str, hint: str = "") -> None:
        super().__init__()
        self.setObjectName("summaryCard")

        title_label = QLabel(title)
        title_label.setObjectName("metricTitle")

        value_label = QLabel(value)
        value_label.setObjectName("metricValue")

        hint_label = QLabel(hint)
        hint_label.setObjectName("mutedText")
        hint_label.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addWidget(hint_label)


class ModernDashboardPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.title = QLabel(tr('داشبورد مدیریتی'))
        self.title.setObjectName("pageTitle")

        self.subtitle = QLabel(tr('نمای خلاصه از وضعیت حسابداری، صندوق/بانک، انبار و چک\u200cها'))
        self.subtitle.setObjectName("mutedText")

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی داشبورد'))
        self.refresh_btn.clicked.connect(self.load_data)

        header = QHBoxLayout()
        header.addWidget(self.refresh_btn)
        header.addStretch()
        text_box = QVBoxLayout()
        text_box.addWidget(self.title)
        text_box.addWidget(self.subtitle)
        header.addLayout(text_box)

        self.cards_grid = QGridLayout()
        self.cards_grid.setSpacing(14)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([tr('کد حساب'), tr('عنوان'), tr('نوع'), tr('بدهکار'), tr('بستانکار')])
        self.table.setAlternatingRowColors(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.addLayout(header)
        layout.addLayout(self.cards_grid)
        layout.addWidget(QLabel(tr('خلاصه تراز حساب\u200cها')))
        layout.addWidget(self.table)

        self.load_data()

    def clear_cards(self) -> None:
        while self.cards_grid.count():
            item = self.cards_grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def load_data(self) -> None:
        self.clear_cards()

        tb = trial_balance()
        pl = profit_loss()
        cash_rows = cash_bank_balance()
        inv_rows = inventory_balance()
        ch = check_summary()["rows"]

        total_debit = sum(float(row["debit"] or 0) for row in tb)
        total_credit = sum(float(row["credit"] or 0) for row in tb)
        cash_balance = sum(float(row["balance"] or 0) for row in cash_rows)
        inventory_units = sum(float(row["balance"] or 0) for row in inv_rows)
        pending_checks = sum(int(row["count_items"] or 0) for row in ch if row["status"] == "pending")
        pending_check_amount = sum(float(row["total_amount"] or 0) for row in ch if row["status"] == "pending")

        cards = [
            MetricCard(tr('جمع بدهکار'), format_money(total_debit), tr('کل گردش بدهکار ثبت\u200cشده')),
            MetricCard(tr('جمع بستانکار'), format_money(total_credit), tr('کل گردش بستانکار ثبت\u200cشده')),
            MetricCard(tr('مانده صندوق و بانک'), format_money(cash_balance), tr('بر اساس حساب\u200cهای نقد و بانک')),
            MetricCard(tr('سود / زیان خالص'), format_money(pl["net_profit"]), tr('گزارش اولیه بر پایه حساب\u200cهای درآمد و هزینه')),
            MetricCard(tr('موجودی عددی کالا'), f"{inventory_units:,.2f}", tr('جمع مانده کالاهای موجودی\u200cدار')),
            MetricCard(tr('چک\u200cهای در جریان'), f"{pending_checks}", ''.join([tr('مبلغ: '), f'{format_money(pending_check_amount)}'])),
        ]

        for i, card in enumerate(cards):
            self.cards_grid.addWidget(card, i // 3, i % 3)

        self.table.setRowCount(min(len(tb), 20))
        for r, row in enumerate(tb[:20]):
            values = [
                row["code"],
                default_label("account", row["code"], row["title"]),
                code_label(row["account_type"]),
                format_money(row["debit"]),
                format_money(row["credit"]),
            ]
            for c, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignCenter if c != 1 else Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()
