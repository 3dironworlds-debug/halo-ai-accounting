from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QComboBox, QGroupBox, QGridLayout, QTableWidget, QTableWidgetItem,
    QMessageBox, QTextEdit
)
from PySide6.QtCore import Qt

from app.accounting.returns import (
    ReturnInput,
    ReturnLineInput,
    list_returnable_invoices,
    get_invoice_return_context,
    create_return,
    list_returns,
)
from app.core.money import parse_float, format_money
from app.ui.layout_utils import make_scroll_page, add_labeled_widget


RETURN_TYPE_LABELS = {
    "sales_return": tr('برگشت از فروش'),
    "purchase_return": tr('برگشت از خرید'),
}


class ReturnsPage(QWidget):
    COL_LINE_ID = 0
    COL_PRODUCT_ID = 1
    COL_LINE_NO = 2
    COL_CODE = 3
    COL_TITLE = 4
    COL_ORIGINAL_QTY = 5
    COL_RETURNED_QTY = 6
    COL_REMAINING_QTY = 7
    COL_RETURN_QTY = 8
    COL_UNIT = 9
    COL_UNIT_PRICE = 10
    COL_DISCOUNT = 11
    COL_NET = 12

    def __init__(self) -> None:
        super().__init__()

        self.return_type = QComboBox()
        self.return_type.addItem(tr('برگشت از فروش'), "sales_return")
        self.return_type.addItem(tr('برگشت از خرید'), "purchase_return")
        self.return_type.currentIndexChanged.connect(self.load_invoices)

        self.return_date = QLineEdit("1405/01/01")
        self.invoice_combo = QComboBox()
        self.description = QLineEdit()

        self.load_invoice_btn = QPushButton(tr('بارگذاری ردیف\u200cهای فاکتور'))
        self.load_invoice_btn.clicked.connect(self.load_invoice_lines)

        self.submit_btn = QPushButton(tr('ثبت برگشت'))
        self.submit_btn.setObjectName("successButton")
        self.submit_btn.clicked.connect(self.submit_return)

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی'))
        self.refresh_btn.clicked.connect(self.reload_all)

        self.info_box = QTextEdit()
        self.info_box.setReadOnly(True)
        self.info_box.setMaximumHeight(105)

        self.lines_table = QTableWidget(0, 13)
        self.lines_table.setHorizontalHeaderLabels([
            "LineID", "ProductID", tr('ردیف'), tr('کد کالا'), tr('عنوان کالا'),
            tr('تعداد فاکتور'), tr('قبلاً برگشتی'), tr('قابل برگشت'), tr('تعداد برگشتی'),
            tr('واحد'), tr('قیمت'), tr('تخفیف برگشت'), tr('خالص برگشت')
        ])
        self.lines_table.setColumnHidden(self.COL_LINE_ID, True)
        self.lines_table.setColumnHidden(self.COL_PRODUCT_ID, True)
        self.lines_table.setAlternatingRowColors(True)
        self.lines_table.setMinimumHeight(300)
        self.lines_table.itemChanged.connect(self.recalculate)

        self.returns_table = QTableWidget(0, 9)
        self.returns_table.setHorizontalHeaderLabels([
            "ID", tr('نوع'), tr('شماره'), tr('تاریخ'), tr('طرف حساب'), tr('فاکتور اصلی'),
            tr('مبلغ'), tr('شماره سند'), tr('شرح')
        ])
        self.returns_table.setColumnHidden(0, True)
        self.returns_table.setAlternatingRowColors(True)
        self.returns_table.setMinimumHeight(240)

        self.total_label = QLabel(tr('جمع برگشت: 0'))
        self.total_label.setObjectName("sectionTitle")

        outer, content_layout = make_scroll_page(
            tr('برگشت فروش/خرید'),
            tr('ثبت برگشت از فروش و برگشت از خرید با سند خودکار و اثر انبار.'),
            min_width=1350,
        )

        form_group = QGroupBox(tr('اطلاعات برگشت'))
        grid = QGridLayout(form_group)
        add_labeled_widget(grid, 0, 0, tr('نوع برگشت'), self.return_type)
        add_labeled_widget(grid, 0, 1, tr('تاریخ برگشت'), self.return_date)
        add_labeled_widget(grid, 0, 2, tr('فاکتور اصلی'), self.invoice_combo)
        add_labeled_widget(grid, 2, 0, tr('شرح'), self.description)
        grid.addWidget(self.load_invoice_btn, 3, 1)
        grid.addWidget(self.submit_btn, 3, 2)
        grid.addWidget(self.refresh_btn, 3, 0)

        lines_group = QGroupBox(tr('ردیف\u200cهای قابل برگشت'))
        lines_layout = QVBoxLayout(lines_group)
        lines_layout.addWidget(self.info_box)
        lines_layout.addWidget(self.total_label)
        lines_layout.addWidget(self.lines_table)

        history_group = QGroupBox(tr('تاریخچه برگشت\u200cها'))
        history_layout = QVBoxLayout(history_group)
        history_layout.addWidget(self.returns_table)

        content_layout.addWidget(form_group)
        content_layout.addWidget(lines_group)
        content_layout.addWidget(history_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_invoices()
        self.load_returns_history()

    def current_return_type(self) -> str:
        return str(self.return_type.currentData())

    def current_invoice_id(self) -> int | None:
        value = self.invoice_combo.currentData()
        return int(value) if value is not None else None

    def load_invoices(self) -> None:
        self.invoice_combo.clear()
        try:
            for inv in list_returnable_invoices(self.current_return_type()):
                label = f"{inv['invoice_no']} | {inv['invoice_date']} | {inv['party_name']} | {format_money(inv['total_net'])}"
                self.invoice_combo.addItem(label, inv["id"])
            self.lines_table.setRowCount(0)
            self.info_box.clear()
            self.recalculate()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def reload_all(self) -> None:
        self.load_invoices()
        self.load_returns_history()

    def load_invoice_lines(self) -> None:
        invoice_id = self.current_invoice_id()
        if not invoice_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا فاکتور اصلی را انتخاب کن.'))
            return
        try:
            data = get_invoice_return_context(invoice_id, self.current_return_type())
            header = data["header"]
            self.info_box.setPlainText(
                ''.join([tr('فاکتور اصلی: '), f"{header['invoice_no']}", tr(' | تاریخ: '), f"{header['invoice_date']}", tr(' | طرف حساب: '), f"{header['party_name']}", tr(' | انبار: '), f"{header.get('warehouse_title') or '-'}", tr(' | مبلغ: '), f"{format_money(header['total_net'])}"])
            )

            self.lines_table.blockSignals(True)
            self.lines_table.setRowCount(len(data["lines"]))
            for r, row in enumerate(data["lines"]):
                values = [
                    row["id"],
                    row["product_id"],
                    row["line_no"],
                    row["product_code"],
                    row["product_title"],
                    row["quantity"],
                    row["returned_quantity"],
                    row["remaining_quantity"],
                    "0",
                    row["unit"],
                    row["unit_price"],
                    "0",
                    "0",
                ]
                for c, value in enumerate(values):
                    item = QTableWidgetItem(str(value))
                    if c == self.COL_TITLE:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    else:
                        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                    if c not in {self.COL_RETURN_QTY, self.COL_DISCOUNT}:
                        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    self.lines_table.setItem(r, c, item)
            self.lines_table.blockSignals(False)
            self.lines_table.resizeColumnsToContents()
            self.recalculate()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def cell_text(self, row: int, col: int) -> str:
        item = self.lines_table.item(row, col)
        return item.text().strip() if item else ""

    def set_cell(self, row: int, col: int, value: str) -> None:
        item = self.lines_table.item(row, col)
        if item is None:
            item = QTableWidgetItem()
            self.lines_table.setItem(row, col, item)
        item.setText(value)

    def recalculate(self) -> None:
        total = 0.0
        self.lines_table.blockSignals(True)
        try:
            for r in range(self.lines_table.rowCount()):
                qty = parse_float(self.cell_text(r, self.COL_RETURN_QTY) or "0")
                price = parse_float(self.cell_text(r, self.COL_UNIT_PRICE) or "0")
                discount = parse_float(self.cell_text(r, self.COL_DISCOUNT) or "0")
                net = max(0.0, qty * price - discount)
                total += net
                self.set_cell(r, self.COL_NET, format_money(net))
        finally:
            self.lines_table.blockSignals(False)
        self.total_label.setText(''.join([tr('جمع برگشت: '), f'{format_money(total)}']))

    def collect_lines(self) -> list[ReturnLineInput]:
        result: list[ReturnLineInput] = []
        for r in range(self.lines_table.rowCount()):
            qty = parse_float(self.cell_text(r, self.COL_RETURN_QTY) or "0")
            if qty <= 0:
                continue
            result.append(ReturnLineInput(
                original_line_id=int(self.cell_text(r, self.COL_LINE_ID)),
                quantity=qty,
                discount=parse_float(self.cell_text(r, self.COL_DISCOUNT) or "0"),
            ))
        return result

    def submit_return(self) -> None:
        try:
            invoice_id = self.current_invoice_id()
            if not invoice_id:
                raise ValueError(tr('فاکتور اصلی انتخاب نشده است.'))
            return_id = create_return(ReturnInput(
                return_type=self.current_return_type(),
                return_date=self.return_date.text(),
                original_invoice_id=invoice_id,
                description=self.description.text(),
                lines=self.collect_lines(),
            ))
            QMessageBox.information(self, tr('ثبت شد'), ''.join([tr('برگشت با شناسه داخلی '), f'{return_id}', tr(' ثبت شد.')]))
            self.load_invoice_lines()
            self.load_returns_history()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def load_returns_history(self) -> None:
        rows = list_returns()
        self.returns_table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            values = [
                row["id"],
                RETURN_TYPE_LABELS.get(row["return_type"], row["return_type"]),
                row["return_no"],
                row["return_date"],
                row["party_name"],
                row["original_invoice_no"],
                format_money(row["total_net"]),
                row.get("journal_doc_no") or "",
                row.get("description") or "",
            ]
            for c, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c not in {4, 8} else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.returns_table.setItem(r, c, item)
        self.returns_table.resizeColumnsToContents()
