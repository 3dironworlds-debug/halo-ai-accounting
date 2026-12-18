from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTextEdit, QMessageBox, QGroupBox, QGridLayout, QComboBox, QTableWidget,
    QTableWidgetItem, QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt

from app.accounting.cashbank import list_cash_bank_accounts
from app.accounting.pos_shift import (
    open_shift, close_shift, list_shifts, shift_summary, export_shift_summary_csv
)
from app.core.money import parse_float, format_money
from app.ui.helpers import set_combo_items, current_combo_id
from app.ui.layout_utils import make_scroll_page, add_labeled_widget


class POSShiftPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.current_shift_id: int | None = None

        self.cash_bank_combo = QComboBox()
        self.opening_cash = QLineEdit("0")
        self.open_note = QLineEdit()
        self.counted_cash = QLineEdit("0")
        self.close_note = QLineEdit()

        self.open_btn = QPushButton(tr('باز کردن شیفت'))
        self.open_btn.setObjectName("successButton")
        self.open_btn.clicked.connect(self.open_current_shift)

        self.close_btn = QPushButton(tr('بستن شیفت'))
        self.close_btn.setObjectName("dangerButton")
        self.close_btn.clicked.connect(self.close_current_shift)

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.reload_all)

        self.export_btn = QPushButton(tr('خروجی CSV شیفت'))
        self.export_btn.clicked.connect(self.export_current)

        self.shift_list = QListWidget()
        self.shift_list.itemClicked.connect(self.open_shift_details)

        self.summary_box = QTextEdit()
        self.summary_box.setReadOnly(True)
        self.summary_box.setMinimumHeight(190)

        self.sales_table = QTableWidget(0, 6)
        self.sales_table.setHorizontalHeaderLabels([tr('شماره'), tr('تاریخ'), tr('زمان ثبت'), tr('مشتری'), tr('مبلغ'), tr('وضعیت')])
        self.sales_table.setAlternatingRowColors(True)
        self.sales_table.setMinimumHeight(260)

        outer, content_layout = make_scroll_page(
            tr('شیفت صندوق'),
            tr('باز کردن، بستن و گزارش پایان شیفت صندوق\u200cدار.'),
            min_width=1250,
        )

        form_group = QGroupBox(tr('عملیات شیفت'))
        grid = QGridLayout(form_group)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)
        add_labeled_widget(grid, 0, 0, tr('صندوق/بانک'), self.cash_bank_combo)
        add_labeled_widget(grid, 0, 1, tr('مبلغ ابتدای شیفت'), self.opening_cash)
        add_labeled_widget(grid, 0, 2, tr('یادداشت باز کردن'), self.open_note)
        add_labeled_widget(grid, 2, 0, tr('مبلغ شمارش\u200cشده'), self.counted_cash)
        add_labeled_widget(grid, 2, 1, tr('یادداشت بستن'), self.close_note)
        grid.addWidget(self.open_btn, 3, 0)
        grid.addWidget(self.close_btn, 3, 1)
        grid.addWidget(self.refresh_btn, 3, 2)
        grid.addWidget(self.export_btn, 4, 2)

        list_group = QGroupBox(tr('لیست شیفت\u200cها'))
        list_layout = QVBoxLayout(list_group)
        list_layout.addWidget(self.shift_list)

        summary_group = QGroupBox(tr('خلاصه شیفت'))
        summary_layout = QVBoxLayout(summary_group)
        summary_layout.addWidget(self.summary_box)

        sales_group = QGroupBox(tr('فروش\u200cهای POS داخل شیفت'))
        sales_layout = QVBoxLayout(sales_group)
        sales_layout.addWidget(self.sales_table)

        top = QHBoxLayout()
        top.addWidget(list_group, 1)
        top.addWidget(summary_group, 2)

        content_layout.addWidget(form_group)
        content_layout.addLayout(top)
        content_layout.addWidget(sales_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_base_data()
        self.load_shifts()

    def load_base_data(self) -> None:
        set_combo_items(self.cash_bank_combo, list_cash_bank_accounts(True), ("code", "title"), kind="cashbank")

    def reload_all(self) -> None:
        self.load_base_data()
        self.load_shifts()
        if self.current_shift_id:
            self.show_summary(self.current_shift_id)

    def load_shifts(self) -> None:
        self.shift_list.clear()
        for s in list_shifts():
            status = tr('باز') if s["status"] == "open" else tr('بسته')
            item = QListWidgetItem(f"{s['shift_no']} | {s['display_name']} | {status} | {s['opened_at']}")
            item.setData(Qt.ItemDataRole.UserRole, s["id"])
            self.shift_list.addItem(item)

    def open_current_shift(self) -> None:
        try:
            shift_id = open_shift(
                current_combo_id(self.cash_bank_combo),
                parse_float(self.opening_cash.text()),
                self.open_note.text(),
            )
            self.current_shift_id = shift_id
            self.load_shifts()
            self.show_summary(shift_id)
            QMessageBox.information(self, tr('شیفت باز شد'), tr('شیفت صندوق با موفقیت باز شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def close_current_shift(self) -> None:
        if not self.current_shift_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک شیفت را انتخاب کن.'))
            return
        try:
            close_shift(
                self.current_shift_id,
                parse_float(self.counted_cash.text()),
                self.close_note.text(),
            )
            self.load_shifts()
            self.show_summary(self.current_shift_id)
            QMessageBox.information(self, tr('شیفت بسته شد'), tr('شیفت صندوق بسته شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def open_shift_details(self, item: QListWidgetItem) -> None:
        self.current_shift_id = int(item.data(Qt.ItemDataRole.UserRole))
        self.show_summary(self.current_shift_id)

    def show_summary(self, shift_id: int) -> None:
        s = shift_summary(shift_id)
        sh = s["shift"]
        diff = s["difference_amount"]
        diff_text = "-" if diff is None else format_money(diff)

        self.summary_box.setPlainText(
            ''.join([tr('شماره شیفت: '), f"{sh['shift_no']}", tr('\nکاربر: '), f"{sh['display_name']}", ' (', f"{sh['username']}", tr(')\nصندوق/بانک: '), f"{sh.get('cash_bank_title') or '-'}", tr('\nوضعیت: '), f"{sh['status']}", tr('\nشروع: '), f"{sh['opened_at']}", tr('\nپایان: '), f"{sh.get('closed_at') or '-'}", tr('\nمبلغ ابتدای شیفت: '), f"{format_money(s['opening_cash'])}", tr('\nتعداد فروش POS: '), f"{s['sales_count']}", tr('\nجمع فروش POS: '), f"{format_money(s['total_sales'])}", tr('\nجمع دریافت POS: '), f"{format_money(s['total_receipts'])}", tr('\nمبلغ مورد انتظار صندوق: '), f"{format_money(s['expected_cash'])}", tr('\nمبلغ شمارش\u200cشده: '), f"{format_money(s['counted_cash'] or 0)}", tr('\nکسری/اضافی: '), f'{diff_text}', tr('\nیادداشت باز کردن: '), f"{sh.get('open_note') or '-'}", tr('\nیادداشت بستن: '), f"{sh.get('close_note') or '-'}"])
        )

        rows = s["sales"]
        self.sales_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            vals = [row["invoice_no"], row["invoice_date"], row["created_at"], row["party_name"], format_money(row["total_net"]), row["status"]]
            for c, value in enumerate(vals):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c != 3 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.sales_table.setItem(r, c, item)
        self.sales_table.resizeColumnsToContents()

    def export_current(self) -> None:
        if not self.current_shift_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک شیفت را انتخاب کن.'))
            return
        try:
            path = export_shift_summary_csv(self.current_shift_id)
            QMessageBox.information(self, tr('خروجی ساخته شد'), ''.join([tr('فایل ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
