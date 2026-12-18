from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from dataclasses import dataclass

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QLineEdit, QTextEdit, QMessageBox, QGroupBox,
    QGridLayout, QListWidget, QListWidgetItem, QComboBox,
    QDialog, QDialogButtonBox, QHeaderView, QFrame, QSplitter, QScrollArea
)
from PySide6.QtCore import Qt

from app.accounting.parties import list_parties
from app.accounting.products import list_products
from app.accounting.inventory import list_warehouses
from app.accounting.invoices import (
    InvoiceInput,
    InvoiceLineInput,
    create_sales_invoice,
    create_purchase_invoice,
    list_invoices,
    get_invoice_details,
)
from app.ai.audit_service import audit_invoice_with_ai
from app.core.money import parse_float, format_money
from app.core.maintenance import create_invoice_print_html
from app.ui.helpers import set_combo_items, current_combo_id


@dataclass
class ProductSelection:
    id: int
    code: str
    title: str
    item_type: str
    unit: str
    sale_price: float
    purchase_price: float
    stock_tracking: int


class ProductSearchDialog(QDialog):
    def __init__(self, products: list[dict], invoice_type: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr('جستجوی کالا / خدمت'))
        self.resize(960, 580)
        self.setLayoutDirection(layout_direction())

        self.products = products
        self.invoice_type = invoice_type
        self.selected_product: ProductSelection | None = None

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(tr('جستجو بر اساس کد یا عنوان کالا/خدمت...'))
        self.search_box.textChanged.connect(self.load_table)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([tr('کد'), tr('عنوان'), tr('نوع'), tr('واحد'), tr('قیمت فروش'), tr('قیمت خرید'), tr('کنترل موجودی')])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.itemDoubleClicked.connect(self.accept_selected)
        self.table.verticalHeader().setDefaultSectionSize(34)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept_selected)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        title = QLabel(tr('انتخاب کالا / خدمت'))
        title.setObjectName("sectionTitle")
        hint = QLabel(tr('برای انتخاب سریع، روی ردیف دوبار کلیک کن.'))
        hint.setObjectName("mutedText")
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addWidget(self.search_box)
        layout.addWidget(self.table)
        layout.addWidget(buttons)

        self.load_table()

    def load_table(self) -> None:
        term = self.search_box.text().strip().lower()
        rows = []
        for product in self.products:
            haystack = f"{product['code']} {product['title']}".lower()
            if not term or term in haystack:
                rows.append(product)

        self.table.setRowCount(len(rows))
        for r, product in enumerate(rows):
            values = [
                product["code"],
                product["title"],
                product["item_type"],
                product["unit"],
                format_money(product["sale_price"]),
                format_money(product["purchase_price"]),
                tr('بله') if product["stock_tracking"] else tr('خیر'),
            ]
            for c, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c != 1 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                item.setData(Qt.ItemDataRole.UserRole, product)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

    def accept_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(self, tr('انتخاب کالا'), tr('ابتدا یک کالا یا خدمت را انتخاب کن.'))
            return

        item = self.table.item(row, 0)
        product = item.data(Qt.ItemDataRole.UserRole)
        self.selected_product = ProductSelection(
            id=int(product["id"]),
            code=str(product["code"]),
            title=str(product["title"]),
            item_type=str(product["item_type"]),
            unit=str(product["unit"]),
            sale_price=float(product["sale_price"] or 0),
            purchase_price=float(product["purchase_price"] or 0),
            stock_tracking=int(product["stock_tracking"] or 0),
        )
        self.accept()


class TotalCard(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("summaryCard")
        self.setMinimumWidth(260)

        self.gross_label = QLabel(tr('ناخالص: 0'))
        self.discount_label = QLabel(tr('تخفیف: 0'))
        self.net_label = QLabel(tr('خالص: 0'))
        self.net_label.setObjectName("metricValue")

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tr('جمع فاکتور')))
        layout.addWidget(self.gross_label)
        layout.addWidget(self.discount_label)
        layout.addWidget(self.net_label)

    def set_totals(self, gross: float, discount: float, net: float) -> None:
        self.gross_label.setText(''.join([tr('ناخالص: '), f'{format_money(gross)}']))
        self.discount_label.setText(''.join([tr('تخفیف: '), f'{format_money(discount)}']))
        self.net_label.setText(''.join([tr('خالص: '), f'{format_money(net)}']))


class InvoicePage(QWidget):
    COL_CODE = 0
    COL_TITLE = 1
    COL_QTY = 2
    COL_UNIT = 3
    COL_PRICE = 4
    COL_DISCOUNT = 5
    COL_NET = 6
    COL_DESC = 7
    COL_PRODUCT_ID = 8

    def __init__(self, invoice_type: str):
        super().__init__()
        self.invoice_type = invoice_type
        self.current_invoice_id: int | None = None
        self.products_cache: list[dict] = []
        self._updating_table = False

        self.invoice_date = QLineEdit("1405/01/01")
        self.party_combo = QComboBox()
        self.warehouse_combo = QComboBox()
        self.description = QLineEdit()
        self.description.setPlaceholderText(tr('شرح کلی فاکتور'))

        self.lines_table = QTableWidget(0, 9)
        self.lines_table.setHorizontalHeaderLabels([
            tr('کد'), tr('عنوان کالا/خدمت'), tr('تعداد'), tr('واحد'), tr('قیمت واحد'), tr('تخفیف'), tr('خالص'), tr('شرح ردیف'), "ProductID"
        ])
        self.lines_table.setAlternatingRowColors(True)
        self.lines_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.lines_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.lines_table.setColumnHidden(self.COL_PRODUCT_ID, True)
        self.lines_table.verticalHeader().setDefaultSectionSize(36)
        self.lines_table.setMinimumHeight(260)
        self.lines_table.horizontalHeader().setSectionResizeMode(self.COL_TITLE, QHeaderView.ResizeMode.Stretch)
        self.lines_table.horizontalHeader().setSectionResizeMode(self.COL_DESC, QHeaderView.ResizeMode.Stretch)
        self.lines_table.itemChanged.connect(self.on_line_changed)
        self.setup_invoice_table_widths()

        self.total_card = TotalCard()

        self.search_product_btn = QPushButton(tr('جستجوی کالا / خدمت'))
        self.search_product_btn.clicked.connect(self.open_product_search)
        self.add_empty_btn = QPushButton(tr('ردیف خالی'))
        self.add_empty_btn.clicked.connect(self.add_empty_line)
        self.remove_line_btn = QPushButton(tr('حذف ردیف'))
        self.remove_line_btn.setObjectName("dangerButton")
        self.remove_line_btn.clicked.connect(self.remove_selected_line)
        self.recalc_btn = QPushButton(tr('محاسبه جمع\u200cها'))
        self.recalc_btn.clicked.connect(self.recalculate_totals)
        self.save_btn = QPushButton(tr('ثبت فاکتور و سند حسابداری'))
        self.save_btn.setObjectName("successButton")
        self.save_btn.clicked.connect(self.save_invoice)
        self.ai_btn = QPushButton(tr('بررسی با AI'))
        self.ai_btn.clicked.connect(self.audit_current)
        self.print_btn = QPushButton(tr('چاپ HTML فاکتور'))
        self.print_btn.clicked.connect(self.print_current_invoice)
        self.reload_btn = QPushButton(tr('بارگذاری اطلاعات پایه'))
        self.reload_btn.clicked.connect(self.load_base_data)
        self.refresh_btn = QPushButton(tr('لیست فاکتورها'))
        self.refresh_btn.clicked.connect(self.load_invoices)

        self.filter_box = QLineEdit()
        self.filter_box.setPlaceholderText(tr('فیلتر فاکتورها بر اساس نام طرف حساب یا شماره...'))
        self.filter_box.textChanged.connect(self.load_invoices)

        self.invoice_list = QListWidget()
        self.invoice_list.itemClicked.connect(self.open_invoice)

        self.details_text = QTextEdit()
        self.details_text.setReadOnly(True)
        self.details_text.setMinimumHeight(180)

        page_title = tr('فاکتور فروش') if invoice_type == "sales" else tr('فاکتور خرید')

        content = QWidget()
        content.setMinimumWidth(1220)
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(10)

        title = QLabel(page_title)
        title.setObjectName("sectionTitle")
        hint = QLabel(tr('تمرکز این نسخه روی جلوگیری از فشردگی فرم\u200cهاست. در صورت کمبود فضا، صفحه اسکرول می\u200cخورد.'))
        hint.setObjectName("mutedText")

        content_layout.addWidget(title)
        content_layout.addWidget(hint)
        content_layout.addWidget(self.build_header_group())
        content_layout.addWidget(self.build_lines_group())
        content_layout.addLayout(self.build_bottom_actions())
        content_layout.addWidget(self.build_registered_invoices_group())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)

        layout = QVBoxLayout(self)
        layout.addWidget(scroll)

        self.load_base_data()
        self.add_empty_line()
        self.load_invoices()
        self.recalculate_totals()

    def setup_invoice_table_widths(self) -> None:
        widths = {
            self.COL_CODE: 110,
            self.COL_QTY: 90,
            self.COL_UNIT: 90,
            self.COL_PRICE: 130,
            self.COL_DISCOUNT: 120,
            self.COL_NET: 140,
        }
        for col, width in widths.items():
            self.lines_table.setColumnWidth(col, width)

    def build_header_group(self) -> QGroupBox:
        group = QGroupBox(tr('سربرگ فاکتور'))
        grid = QGridLayout(group)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)

        fields = [
            (tr('تاریخ'), self.invoice_date),
            (tr('طرف حساب'), self.party_combo),
            (tr('انبار'), self.warehouse_combo),
            (tr('شرح'), self.description),
        ]
        positions = [(0,0), (0,1), (2,0), (2,1)]
        for (label, widget), (row, col) in zip(fields, positions):
            l = QLabel(label)
            l.setObjectName("mutedText")
            grid.addWidget(l, row, col)
            grid.addWidget(widget, row + 1, col)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        return group

    def build_lines_group(self) -> QGroupBox:
        group = QGroupBox(tr('ردیف\u200cهای فاکتور'))
        layout = QVBoxLayout(group)

        button_grid = QGridLayout()
        buttons = [self.search_product_btn, self.add_empty_btn, self.remove_line_btn, self.recalc_btn]
        for i, btn in enumerate(buttons):
            button_grid.addWidget(btn, i // 2, i % 2)

        layout.addLayout(button_grid)
        layout.addWidget(self.lines_table)
        return group

    def build_bottom_actions(self) -> QHBoxLayout:
        wrapper = QHBoxLayout()

        action_group = QGroupBox(tr('عملیات فاکتور'))
        action_grid = QGridLayout(action_group)
        buttons = [self.save_btn, self.ai_btn, self.print_btn, self.reload_btn, self.refresh_btn]
        for i, btn in enumerate(buttons):
            action_grid.addWidget(btn, i // 3, i % 3)

        wrapper.addWidget(action_group, 1)
        wrapper.addWidget(self.total_card)
        return wrapper

    def build_registered_invoices_group(self) -> QGroupBox:
        group = QGroupBox(tr('فاکتورهای ثبت\u200cشده و جزئیات'))
        layout = QVBoxLayout(group)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setMinimumHeight(260)

        list_side = QWidget()
        list_layout = QVBoxLayout(list_side)
        list_layout.setContentsMargins(0, 0, 0, 0)
        list_layout.addWidget(self.filter_box)
        list_layout.addWidget(self.invoice_list)

        detail_side = QWidget()
        detail_layout = QVBoxLayout(detail_side)
        detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_layout.addWidget(self.details_text)

        splitter.addWidget(detail_side)
        splitter.addWidget(list_side)
        splitter.setSizes([760, 420])

        layout.addWidget(splitter)
        return group

    def load_base_data(self):
        parties = list_parties(active_only=True)
        if self.invoice_type == "sales":
            parties = [p for p in parties if p["party_type"] in ("customer", "general")]
        else:
            parties = [p for p in parties if p["party_type"] in ("vendor", "general")]

        set_combo_items(self.party_combo, parties, ("code", "name"), kind="party")
        set_combo_items(self.warehouse_combo, list_warehouses(active_only=True), ("code", "title"), kind="warehouse")
        self.products_cache = list_products(active_only=True)

    def on_line_changed(self, item: QTableWidgetItem) -> None:
        if self._updating_table:
            return
        if item.column() in (self.COL_QTY, self.COL_PRICE, self.COL_DISCOUNT):
            self.recalculate_totals()

    def open_product_search(self) -> None:
        if not self.products_cache:
            self.load_base_data()

        dialog = ProductSearchDialog(self.products_cache, self.invoice_type, self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected_product:
            self.add_product_line(dialog.selected_product)

    def add_product_line(self, product: ProductSelection) -> None:
        row = self.lines_table.rowCount()
        self.lines_table.insertRow(row)

        price = product.sale_price if self.invoice_type == "sales" else product.purchase_price
        if price <= 0 and self.invoice_type == "purchase":
            price = product.sale_price

        values = [
            product.code,
            product.title,
            "1",
            product.unit,
            str(price),
            "0",
            "0",
            "",
            str(product.id),
        ]
        self.set_row_values(row, values)
        self.recalculate_totals()

    def add_empty_line(self) -> None:
        row = self.lines_table.rowCount()
        self.lines_table.insertRow(row)
        self.set_row_values(row, ["", "", "1", "", "0", "0", "0", "", ""])

    def set_row_values(self, row: int, values: list[str]) -> None:
        self._updating_table = True
        try:
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col in (self.COL_CODE, self.COL_TITLE, self.COL_UNIT, self.COL_DESC):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                else:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.lines_table.setItem(row, col, item)
        finally:
            self._updating_table = False

    def remove_selected_line(self) -> None:
        row = self.lines_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, tr('حذف ردیف'), tr('ابتدا یک ردیف را انتخاب کن.'))
            return
        self.lines_table.removeRow(row)
        self.recalculate_totals()

    def _cell(self, row: int, col: int) -> str:
        item = self.lines_table.item(row, col)
        return item.text().strip() if item else ""

    def product_by_code(self, code: str) -> dict | None:
        for product in self.products_cache:
            if str(product["code"]).strip().lower() == code.strip().lower():
                return product
        return None

    def product_by_id(self, product_id: int) -> dict | None:
        for product in self.products_cache:
            if int(product["id"]) == int(product_id):
                return product
        return None

    def ensure_product_in_row(self, row: int) -> dict:
        product_id_text = self._cell(row, self.COL_PRODUCT_ID)
        code = self._cell(row, self.COL_CODE)

        product = None
        if product_id_text:
            product = self.product_by_id(int(product_id_text))
        if product is None and code:
            product = self.product_by_code(code)

        if product is None:
            raise ValueError(''.join([tr('ردیف '), f'{row + 1}', tr(': کالا/خدمت پیدا نشد. از دکمه جستجوی کالا استفاده کن.')]))

        if not product_id_text:
            self._updating_table = True
            try:
                self.lines_table.setItem(row, self.COL_PRODUCT_ID, QTableWidgetItem(str(product["id"])))
                title_item = QTableWidgetItem(str(product["title"]))
                unit_item = QTableWidgetItem(str(product["unit"]))
                title_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                unit_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.lines_table.setItem(row, self.COL_TITLE, title_item)
                self.lines_table.setItem(row, self.COL_UNIT, unit_item)
            finally:
                self._updating_table = False

        return product

    def recalculate_totals(self) -> tuple[float, float, float]:
        gross_total = 0.0
        discount_total = 0.0
        net_total = 0.0

        self._updating_table = True
        try:
            for row in range(self.lines_table.rowCount()):
                code = self._cell(row, self.COL_CODE)
                product_id = self._cell(row, self.COL_PRODUCT_ID)
                if not code and not product_id:
                    continue

                qty = parse_float(self._cell(row, self.COL_QTY))
                price = parse_float(self._cell(row, self.COL_PRICE))
                discount = parse_float(self._cell(row, self.COL_DISCOUNT))

                gross = qty * price
                net = gross - discount

                gross_total += gross
                discount_total += discount
                net_total += net

                net_item = QTableWidgetItem(format_money(net))
                net_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.lines_table.setItem(row, self.COL_NET, net_item)
        finally:
            self._updating_table = False

        self.total_card.set_totals(gross_total, discount_total, net_total)
        return gross_total, discount_total, net_total

    def collect_lines(self) -> list[InvoiceLineInput]:
        lines: list[InvoiceLineInput] = []

        for row in range(self.lines_table.rowCount()):
            code = self._cell(row, self.COL_CODE)
            product_id_text = self._cell(row, self.COL_PRODUCT_ID)

            if not code and not product_id_text:
                continue

            product = self.ensure_product_in_row(row)
            qty = parse_float(self._cell(row, self.COL_QTY))
            price = parse_float(self._cell(row, self.COL_PRICE))
            discount = parse_float(self._cell(row, self.COL_DISCOUNT))
            desc = self._cell(row, self.COL_DESC)

            lines.append(
                InvoiceLineInput(
                    product_id=int(product["id"]),
                    description=desc,
                    quantity=qty,
                    unit_price=price,
                    discount=discount,
                )
            )

        if not lines:
            raise ValueError(tr('فاکتور باید حداقل یک ردیف کالا یا خدمت داشته باشد.'))

        return lines

    def save_invoice(self):
        try:
            self.recalculate_totals()
            party_id = current_combo_id(self.party_combo)
            warehouse_id = current_combo_id(self.warehouse_combo)
            invoice = InvoiceInput(
                invoice_date=self.invoice_date.text(),
                party_id=party_id or 0,
                warehouse_id=warehouse_id,
                description=self.description.text(),
                lines=self.collect_lines(),
            )

            invoice_id = create_sales_invoice(invoice) if self.invoice_type == "sales" else create_purchase_invoice(invoice)
            self.current_invoice_id = invoice_id
            QMessageBox.information(self, tr('ثبت شد'), tr('فاکتور و سند حسابداری ثبت شد.'))
            self.load_invoices()
            self.show_invoice(invoice_id)
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def load_invoices(self):
        self.invoice_list.clear()
        term = self.filter_box.text().strip().lower()

        for row in list_invoices(self.invoice_type):
            text = ''.join([tr('فاکتور '), f"{row['invoice_no']}", ' | ', f"{row['invoice_date']}", ' | ', f"{row['party_name']}", ' | ', f"{format_money(row['total_net'])}"])
            if term and term not in text.lower():
                continue
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, row["id"])
            self.invoice_list.addItem(item)

    def open_invoice(self, item):
        self.current_invoice_id = int(item.data(Qt.ItemDataRole.UserRole))
        self.show_invoice(self.current_invoice_id)

    def show_invoice(self, invoice_id):
        data = get_invoice_details(invoice_id)
        h = data["header"]
        lines = data["lines"]

        out = [
            ''.join([tr('شناسه داخلی فاکتور: '), f"{h['id']}"]),
            ''.join([tr('شماره فاکتور: '), f"{h['invoice_no']}"]),
            ''.join([tr('نوع: '), f"{h['invoice_type']}"]),
            ''.join([tr('تاریخ: '), f"{h['invoice_date']}"]),
            ''.join([tr('شخص: '), f"{h['party_code']}", ' - ', f"{h['party_name']}"]),
            ''.join([tr('انبار: '), f"{h.get('warehouse_title') or '-'}"]),
            ''.join([tr('شماره سند حسابداری: '), f"{h.get('journal_doc_no') or '-'}"]),
            ''.join([tr('شرح: '), f"{h.get('description') or ''}"]),
            "",
            ''.join([tr('جمع ناخالص: '), f"{format_money(h['total_gross'])}"]),
            ''.join([tr('جمع تخفیف: '), f"{format_money(h['total_discount'])}"]),
            ''.join([tr('جمع خالص: '), f"{format_money(h['total_net'])}"]),
            "",
            tr('ردیف\u200cها:'),
        ]

        for line in lines:
            out.append(
                ''.join([f"{line['line_no']}", '. ', f"{line['product_code']}", ' - ', f"{line['product_title']}", tr(' | تعداد '), f"{line['quantity']}", ' ', f"{line['unit']}", tr(' | قیمت '), f"{format_money(line['unit_price'])}", tr(' | تخفیف '), f"{format_money(line['discount'])}", tr(' | خالص '), f"{format_money(line['net_amount'])}"])
            )

        self.details_text.setPlainText("\n".join(out))

    def audit_current(self):
        if not self.current_invoice_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک فاکتور را انتخاب یا ثبت کنید.'))
            return
        self.details_text.setPlainText(tr('در حال بررسی با AI...'))
        result = audit_invoice_with_ai(self.current_invoice_id)
        self.show_invoice(self.current_invoice_id)
        self.details_text.append(tr('\n\n--- نتیجه AI ---\n') + result.text)

    def print_current_invoice(self) -> None:
        if not self.current_invoice_id:
            QMessageBox.warning(self, tr('چاپ فاکتور'), tr('ابتدا یک فاکتور را انتخاب یا ثبت کنید.'))
            return

        try:
            path = create_invoice_print_html(self.current_invoice_id)
            QMessageBox.information(self, tr('چاپ HTML'), ''.join([tr('فایل چاپ ساخته شد:\n'), f'{path}']))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
