from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from typing import Callable

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTableWidget, QTableWidgetItem, QGroupBox, QMessageBox
)
from PySide6.QtCore import Qt

from app.ui.layout_utils import make_scroll_page


REPORTS = [
    (tr('عمومی'), tr('داشبورد مدیریتی'), "dashboard", tr('نمای خلاصه وضعیت سیستم')),
    (tr('حسابداری'), tr('سود و زیان و دفتر حساب'), "reports", tr('دفتر حساب، سود و زیان اولیه')),
    (tr('حسابداری'), tr('اسناد حسابداری'), "journal", tr('ثبت و مشاهده اسناد')),
    (tr('حسابداری'), tr('اطلاعات اول دوره'), "opening_balances", tr('ورود مانده ابتدای دوره')),
    (tr('حسابداری'), tr('ترازنامه'), "balance_sheet", tr('گزارش وضعیت مالی')),
    (tr('حسابداری'), tr('دریافتنی / پرداختنی'), "receivables_payables", tr('مانده اشخاص دریافتنی و پرداختنی')),
    (tr('حسابداری'), tr('مرور حساب\u200cها'), "account_review", tr('مرور گردش و مانده حساب\u200cها')),
    (tr('اشخاص'), tr('مانده اشخاص'), "party_balances", tr('مانده مشتری\u200cها، فروشنده\u200cها و اشخاص')),
    (tr('اشخاص'), tr('دفتر تفصیلی اشخاص'), "party_ledger", tr('ریز گردش یک شخص')),
    (tr('اشخاص'), tr('فروش بر اساس مشتری'), "sales_by_party", tr('مشتریان پرفروش و جمع فروش')),
    (tr('کالا و انبار'), tr('انبار و موجودی'), "inventory", tr('گزارش تعداد موجودی')),
    (tr('کالا و انبار'), tr('ارزش ریالی موجودی'), "inventory_value", tr('ارزش موجودی با میانگین موزون')),
    (tr('کالا و انبار'), tr('هشدار موجودی'), "stock_alerts", tr('کالاهای کم\u200cموجود و نقطه سفارش')),
    (tr('کالا و انبار'), tr('سود کالا'), "product_profit", tr('سود کالا بر اساس میانگین موزون')),
    (tr('مالی'), tr('صندوق و بانک'), "cashbank_report", tr('مانده حساب\u200cهای نقد و بانک')),
    (tr('مالی'), tr('سررسید چک\u200cها'), "due_checks", tr('چک\u200cهای در جریان و سررسید')),
    (tr('فروشگاهی'), tr('فروش روزانه POS'), "daily_pos_sales", tr('فروش و دریافت\u200cهای روزانه POS')),
    (tr('بازرگانی'), tr('برگشت فروش/خرید'), "returns", tr('ثبت و مشاهده برگشت از فروش و خرید')),
    (tr('فروشگاهی'), tr('شیفت صندوق'), "pos_shift", tr('گزارش و کنترل صندوق\u200cدار')),
    (tr('مدیریت'), "Audit Trail", "management", tr('لاگ عملیات کاربران و تغییرات')),
]


class ReportCenterPage(QWidget):
    def __init__(self, open_page: Callable[[str], None]) -> None:
        super().__init__()
        self.open_page = open_page
        self.rows = REPORTS

        self.filter_box = QLineEdit()
        self.filter_box.setPlaceholderText(tr('جستجو در گزارش\u200cها...'))
        self.filter_box.textChanged.connect(self.apply_filter)

        self.open_btn = QPushButton(tr('باز کردن گزارش انتخاب\u200cشده'))
        self.open_btn.setObjectName("successButton")
        self.open_btn.clicked.connect(self.open_selected)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr('گروه'), tr('گزارش'), tr('کلید'), tr('توضیح')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)
        self.table.cellDoubleClicked.connect(lambda _r, _c: self.open_selected())

        outer, content_layout = make_scroll_page(
            tr('مرکز گزارش\u200cها'),
            tr('همه گزارش\u200cهای مهم نرم\u200cافزار در یک مرکز قابل جستجو و گروه\u200cبندی\u200cشده.'),
            min_width=1180,
        )

        top = QHBoxLayout()
        top.addWidget(self.filter_box)
        top.addWidget(self.open_btn)

        group = QGroupBox(tr('فهرست گزارش\u200cها'))
        group_layout = QVBoxLayout(group)
        group_layout.addLayout(top)
        group_layout.addWidget(self.table)

        content_layout.addWidget(group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.apply_filter()

    def apply_filter(self) -> None:
        term = self.filter_box.text().strip().lower()
        filtered = []
        for group, title, key, desc in self.rows:
            text = f"{group} {title} {key} {desc}".lower()
            if not term or term in text:
                filtered.append((group, title, key, desc))

        self.table.setRowCount(len(filtered))
        for r, row in enumerate(filtered):
            for c, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c != 3 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)

        self.table.resizeColumnsToContents()

    def open_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک گزارش را انتخاب کن.'))
            return
        key_item = self.table.item(row, 2)
        if not key_item:
            return
        self.open_page(key_item.text())
