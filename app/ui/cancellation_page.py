from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QLineEdit, QTextEdit, QMessageBox, QGroupBox,
    QGridLayout, QComboBox
)
from PySide6.QtCore import Qt

from app.accounting.cancellations import (
    list_cancel_candidates,
    get_cancel_target_details,
    cancel_entity,
)
from app.core.money import format_money
from app.ui.layout_utils import make_scroll_page, add_labeled_widget


ENTITY_LABELS = {
    "sales_invoice": tr('فاکتور فروش'),
    "purchase_invoice": tr('فاکتور خرید'),
    "receipt_payment": tr('دریافت/پرداخت'),
    "check": tr('چک'),
}


class CancellationPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.entity_type = QComboBox()
        for key, label in ENTITY_LABELS.items():
            self.entity_type.addItem(label, key)

        self.entity_id = QLineEdit()
        self.cancel_date = QLineEdit("1405/01/01")
        self.reason = QTextEdit()
        self.reason.setMaximumHeight(90)
        self.reason.setPlaceholderText(tr('دلیل ابطال را دقیق بنویس...'))

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setMinimumHeight(160)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([tr('نوع'), tr('شناسه'), tr('شماره'), tr('تاریخ'), tr('طرف حساب'), tr('مبلغ'), tr('وضعیت'), tr('شرح')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(420)
        self.table.itemSelectionChanged.connect(self.load_selected_row)

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی لیست'))
        self.refresh_btn.clicked.connect(self.load_candidates)

        self.details_btn = QPushButton(tr('نمایش جزئیات'))
        self.details_btn.clicked.connect(self.show_details)

        self.cancel_btn = QPushButton(tr('ابطال کنترل\u200cشده'))
        self.cancel_btn.setObjectName("dangerButton")
        self.cancel_btn.clicked.connect(self.cancel_selected)

        outer, content_layout = make_scroll_page(
            tr('ابطال عملیات'),
            tr('فاکتور، دریافت/پرداخت یا چک ثبت\u200cشده حذف نمی\u200cشود؛ با سند معکوس و ثبت لاگ ابطال می\u200cشود.'),
            min_width=1250,
        )

        form_group = QGroupBox(tr('اطلاعات ابطال'))
        grid = QGridLayout(form_group)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)
        add_labeled_widget(grid, 0, 0, tr('نوع عملیات'), self.entity_type)
        add_labeled_widget(grid, 0, 1, tr('شناسه داخلی'), self.entity_id)
        add_labeled_widget(grid, 0, 2, tr('تاریخ ابطال'), self.cancel_date)
        reason_label = QLabel(tr('دلیل ابطال'))
        reason_label.setObjectName("mutedText")
        grid.addWidget(reason_label, 2, 0)
        grid.addWidget(self.reason, 3, 0, 1, 3)

        button_row = QHBoxLayout()
        for btn in [self.refresh_btn, self.details_btn, self.cancel_btn]:
            button_row.addWidget(btn)
        button_row.addStretch()

        details_group = QGroupBox(tr('جزئیات عملیات انتخاب\u200cشده'))
        details_layout = QVBoxLayout(details_group)
        details_layout.addWidget(self.details)

        table_group = QGroupBox(tr('لیست عملیات قابل بررسی'))
        table_layout = QVBoxLayout(table_group)
        table_layout.addWidget(self.table)

        content_layout.addWidget(form_group)
        content_layout.addLayout(button_row)
        content_layout.addWidget(details_group)
        content_layout.addWidget(table_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_candidates()

    def load_candidates(self) -> None:
        rows = list_cancel_candidates()
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            values = [
                ENTITY_LABELS.get(row["entity_type"], row["entity_type"]),
                row["entity_id"],
                row["doc_no"],
                row["doc_date"],
                row["party_name"],
                format_money(row["amount"] or 0),
                row["status"],
                row.get("description") or "",
            ]
            for c, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setData(Qt.ItemDataRole.UserRole, row)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c not in (4, 7) else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()

    def load_selected_row(self) -> None:
        row_index = self.table.currentRow()
        if row_index < 0:
            return
        item = self.table.item(row_index, 0)
        row = item.data(Qt.ItemDataRole.UserRole)
        index = self.entity_type.findData(row["entity_type"])
        if index >= 0:
            self.entity_type.setCurrentIndex(index)
        self.entity_id.setText(str(row["entity_id"]))
        self.show_details()

    def show_details(self) -> None:
        try:
            etype = str(self.entity_type.currentData())
            eid = int(self.entity_id.text().strip())
            self.details.setPlainText(get_cancel_target_details(etype, eid))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def cancel_selected(self) -> None:
        reply = QMessageBox.question(
            self,
            tr('تأیید ابطال'),
            tr('این عملیات حذف نمی\u200cشود، اما با سند معکوس ابطال خواهد شد. ادامه می\u200cدهید؟'),
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            etype = str(self.entity_type.currentData())
            eid = int(self.entity_id.text().strip())
            reverse_id = cancel_entity(etype, eid, self.cancel_date.text(), self.reason.toPlainText())
            if reverse_id:
                QMessageBox.information(self, tr('ابطال شد'), ''.join([tr('عملیات ابطال شد و سند معکوس داخلی '), f'{reverse_id}', tr(' ساخته شد.')]))
            else:
                QMessageBox.information(self, tr('ابطال شد'), tr('عملیات ابطال شد. برای این مورد سند معکوس لازم نبود.'))
            self.load_candidates()
            self.show_details()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
