from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction, default_label

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTableWidget, QTableWidgetItem, QGroupBox, QMessageBox, QComboBox
)
from PySide6.QtCore import Qt

from app.accounting.financial_statements import (
    balance_sheet,
    receivables_payables,
    account_balances,
    export_balance_sheet_csv,
    export_receivables_payables_csv,
    export_account_balances_csv,
)
from app.core.money import format_money
from app.ui.layout_utils import make_scroll_page


class BalanceSheetPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("sectionTitle")

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([tr('گروه'), tr('کد'), tr('عنوان'), tr('نوع'), tr('بدهکار'), tr('بستانکار'), tr('مانده')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)

        outer, content_layout = make_scroll_page(
            tr('ترازنامه'),
            tr('گزارش وضعیت مالی شامل دارایی، بدهی، حقوق صاحبان سرمایه و سود/زیان جاری.'),
            min_width=1250,
        )

        top = QHBoxLayout()
        top.addWidget(self.refresh_btn)
        top.addWidget(self.export_btn)
        top.addStretch()

        group = QGroupBox(tr('ترازنامه'))
        layout = QVBoxLayout(group)
        layout.addLayout(top)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.table)

        content_layout.addWidget(group)

        main = QVBoxLayout(self)
        main.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        data = balance_sheet()
        status = tr('تراز') if data["is_balanced"] else tr('دارای اختلاف')
        self.summary_label.setText(
            ''.join([tr('جمع دارایی: '), f"{format_money(data['total_assets'])}", tr(' | جمع بدهی: '), f"{format_money(data['total_liabilities'])}", tr(' | حقوق صاحبان سرمایه + سود/زیان: '), f"{format_money(data['equity_with_profit'])}", tr(' | اختلاف: '), f"{format_money(data['difference'])}", tr(' | وضعیت: '), f'{status}'])
        )

        rows = data["rows"]
        self.table.setRowCount(len(rows))
        keys = ["group", "code", "title", "account_type", "debit", "credit", "balance"]
        for r, row in enumerate(rows):
            for c, key in enumerate(keys):
                value = row.get(key, "")
                if key == "title":
                    value = default_label("account", row["code"], value)
                if key in {"debit", "credit", "balance"}:
                    value = format_money(value or 0)
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if key != "title" else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()

    def export_csv(self) -> None:
        try:
            path = export_balance_sheet_csv()
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))


class ReceivablesPayablesPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.as_of_date = QLineEdit("1405/01/01")

        self.filter_side = QComboBox()
        self.filter_side.addItem(tr('همه'), "all")
        self.filter_side.addItem(tr('فقط دریافتنی'), "receivable")
        self.filter_side.addItem(tr('فقط پرداختنی'), "payable")
        self.filter_side.addItem(tr('تسویه'), "zero")
        self.filter_side.currentIndexChanged.connect(self.load_data)

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("sectionTitle")

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.table = QTableWidget(0, 11)
        self.table.setHorizontalHeaderLabels([
            "ID", tr('کد'), tr('نام'), tr('نوع شخص'), tr('بدهکار'), tr('بستانکار'), tr('مانده'),
            tr('وضعیت'), tr('مبلغ'), tr('آخرین سند'), tr('سن')
        ])
        self.table.setColumnHidden(0, True)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)

        outer, content_layout = make_scroll_page(
            tr('دریافتنی / پرداختنی اشخاص'),
            tr('گزارش مانده اشخاص با طبقه\u200cبندی دریافتنی و پرداختنی و سن تقریبی مانده.'),
            min_width=1280,
        )

        top = QHBoxLayout()
        top.addWidget(QLabel(tr('تاریخ مبنا')))
        top.addWidget(self.as_of_date)
        top.addWidget(QLabel(tr('فیلتر')))
        top.addWidget(self.filter_side)
        top.addWidget(self.refresh_btn)
        top.addWidget(self.export_btn)
        top.addStretch()

        group = QGroupBox(tr('اشخاص دریافتنی و پرداختنی'))
        layout = QVBoxLayout(group)
        layout.addLayout(top)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.table)

        content_layout.addWidget(group)

        main = QVBoxLayout(self)
        main.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        rows = receivables_payables(self.as_of_date.text())
        side_filter = str(self.filter_side.currentData())
        if side_filter != "all":
            rows = [r for r in rows if r["side"] == side_filter]

        total_receivable = sum(float(r["amount"] or 0) for r in rows if r["side"] == "receivable")
        total_payable = sum(float(r["amount"] or 0) for r in rows if r["side"] == "payable")

        self.summary_label.setText(
            ''.join([tr('تعداد: '), f'{len(rows)}', tr(' | دریافتنی: '), f'{format_money(total_receivable)}', tr(' | پرداختنی: '), f'{format_money(total_payable)}'])
        )

        keys = [
            "party_id", "party_code", "party_name", "party_type", "debit", "credit", "balance",
            "side_label", "amount", "last_doc_date", "aging_bucket",
        ]
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, key in enumerate(keys):
                value = row.get(key, "")
                if key in {"debit", "credit", "balance", "amount"}:
                    value = format_money(value or 0)
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if key != "party_name" else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()

    def export_csv(self) -> None:
        try:
            path = export_receivables_payables_csv(self.as_of_date.text())
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))


class AccountReviewPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.type_filter = QComboBox()
        self.type_filter.addItem(tr('همه'), "all")
        self.type_filter.addItem(tr('دارایی'), "asset")
        self.type_filter.addItem(tr('بدهی'), "liability")
        self.type_filter.addItem(tr('سرمایه'), "equity")
        self.type_filter.addItem(tr('درآمد'), "revenue")
        self.type_filter.addItem(tr('هزینه'), "expense")
        self.type_filter.currentIndexChanged.connect(self.load_data)

        self.summary_label = QLabel("")
        self.summary_label.setObjectName("sectionTitle")

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.load_data)

        self.export_btn = QPushButton(tr('خروجی CSV'))
        self.export_btn.clicked.connect(self.export_csv)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels([
            "ID", tr('کد'), tr('عنوان'), tr('نوع'), tr('سطح'), tr('بدهکار'), tr('بستانکار'), tr('مانده نرمال'), tr('طرف نرمال')
        ])
        self.table.setColumnHidden(0, True)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)

        outer, content_layout = make_scroll_page(
            tr('مرور حساب\u200cها'),
            tr('مرور گردش و مانده حساب\u200cها به تفکیک نوع حساب.'),
            min_width=1250,
        )

        top = QHBoxLayout()
        top.addWidget(QLabel(tr('نوع حساب')))
        top.addWidget(self.type_filter)
        top.addWidget(self.refresh_btn)
        top.addWidget(self.export_btn)
        top.addStretch()

        group = QGroupBox(tr('مانده حساب\u200cها'))
        layout = QVBoxLayout(group)
        layout.addLayout(top)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.table)

        content_layout.addWidget(group)

        main = QVBoxLayout(self)
        main.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        rows = account_balances()
        account_type = str(self.type_filter.currentData())
        if account_type != "all":
            rows = [r for r in rows if r["account_type"] == account_type]

        total_debit = sum(float(r["debit"] or 0) for r in rows)
        total_credit = sum(float(r["credit"] or 0) for r in rows)
        self.summary_label.setText(
            ''.join([tr('تعداد حساب: '), f'{len(rows)}', tr(' | جمع بدهکار: '), f'{format_money(total_debit)}', tr(' | جمع بستانکار: '), f'{format_money(total_credit)}'])
        )

        keys = ["id", "code", "title", "account_type_label", "level", "debit", "credit", "normal_balance", "normal_side"]
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, key in enumerate(keys):
                value = row.get(key, "")
                if key in {"debit", "credit", "normal_balance"}:
                    value = format_money(value or 0)
                if key == "normal_side":
                    value = tr('بدهکار') if value == "debit" else tr('بستانکار')
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if key != "title" else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()

    def export_csv(self) -> None:
        try:
            path = export_account_balances_csv()
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
