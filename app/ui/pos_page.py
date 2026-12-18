from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

import webbrowser
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtGui import QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTableWidget, QTableWidgetItem, QMessageBox, QGroupBox, QGridLayout,
    QComboBox, QTextEdit, QAbstractItemView, QListWidget, QListWidgetItem,
    QSplitter
)
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHeaderView

from app.accounting.pos import POSInput, POSLineInput, create_pos_sale
from app.accounting.pos_hold import save_held_sale, list_held_sales, load_held_sale, delete_held_sale
from app.accounting.pos_shift import get_active_shift
from app.accounting.products import list_products
from app.accounting.parties import list_parties
from app.accounting.inventory import list_warehouses
from app.accounting.cashbank import list_cash_bank_accounts
from app.accounting.inventory_controls import current_stock_balance
from app.core.money import parse_float, format_money
from app.ui.helpers import set_combo_items, current_combo_id
from app.ui.layout_utils import make_scroll_page, add_labeled_widget


@dataclass
class ProductCacheItem:
    id: int
    code: str
    title: str
    unit: str
    barcode: str
    sale_price: float
    stock_tracking: int


class POSPage(QWidget):
    COL_PRODUCT_ID = 0
    COL_CODE = 1
    COL_TITLE = 2
    COL_QTY = 3
    COL_UNIT = 4
    COL_PRICE = 5
    COL_DISCOUNT = 6
    COL_NET = 7
    COL_STOCK = 8

    def __init__(self) -> None:
        super().__init__()
        self.products: list[ProductCacheItem] = []
        self._updating = False
        self.last_result: dict | None = None
        self.last_receipt_path: str | None = None

        self.sale_date = QLineEdit("1405/01/01")
        self.party_combo = QComboBox()
        self.warehouse_combo = QComboBox()
        self.cash_bank_combo = QComboBox()

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(tr('بارکد، کد کالا یا بخشی از نام کالا را وارد کن و Enter بزن...'))
        self.search_box.returnPressed.connect(self.add_by_search)

        self.qty_box = QLineEdit("1")
        self.qty_box.setPlaceholderText(tr('تعداد'))

        self.description = QLineEdit(tr('فروش سریع POS'))

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(["ID", tr('کد'), tr('کالا'), tr('تعداد'), tr('واحد'), tr('قیمت'), tr('تخفیف'), tr('خالص'), tr('موجودی')])
        self.table.setColumnHidden(self.COL_PRODUCT_ID, True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setMinimumHeight(330)
        self.table.horizontalHeader().setSectionResizeMode(self.COL_TITLE, QHeaderView.ResizeMode.Stretch)
        self.table.itemChanged.connect(self.recalculate)

        self.gross_label = QLabel(tr('ناخالص: 0'))
        self.discount_label = QLabel(tr('تخفیف ردیف\u200cها: 0'))
        self.global_discount = QLineEdit("0")
        self.global_discount.textChanged.connect(self.recalculate)

        self.net_label = QLabel(tr('قابل پرداخت: 0'))
        self.net_label.setObjectName("metricValue")

        self.received_amount = QLineEdit("0")
        self.received_amount.textChanged.connect(self.recalculate)
        self.change_label = QLabel(tr('برگشتی: 0 | باقی\u200cمانده: 0'))
        self.change_label.setObjectName("sectionTitle")

        self.add_btn = QPushButton(tr('افزودن کالا'))
        self.add_btn.clicked.connect(self.add_by_search)

        self.remove_btn = QPushButton(tr('حذف ردیف'))
        self.remove_btn.setObjectName("dangerButton")
        self.remove_btn.clicked.connect(self.remove_selected)

        self.clear_btn = QPushButton(tr('پاک کردن فروش'))
        self.clear_btn.clicked.connect(self.clear_sale_only)

        self.reload_btn = QPushButton(tr('بارگذاری اطلاعات پایه'))
        self.reload_btn.clicked.connect(self.load_base_data)

        self.hold_btn = QPushButton(tr('نگه\u200cداشتن فروش'))
        self.hold_btn.clicked.connect(self.hold_current_sale)

        self.load_hold_btn = QPushButton(tr('بازیابی فروش'))
        self.load_hold_btn.clicked.connect(self.restore_selected_hold)

        self.delete_hold_btn = QPushButton(tr('حذف فروش نگه\u200cداشته\u200cشده'))
        self.delete_hold_btn.setObjectName("dangerButton")
        self.delete_hold_btn.clicked.connect(self.delete_selected_hold)

        self.checkout_btn = QPushButton(tr('ثبت فروش سریع'))
        self.checkout_btn.setObjectName("successButton")
        self.checkout_btn.clicked.connect(self.checkout)

        self.open_receipt_btn = QPushButton(tr('باز کردن آخرین فیش'))
        self.open_receipt_btn.clicked.connect(self.open_last_receipt)

        self.shift_label = QLabel(tr('شیفت فعال: بررسی نشده'))
        self.shift_label.setObjectName('sectionTitle')

        self.result_box = QTextEdit()
        self.result_box.setReadOnly(True)
        self.result_box.setMinimumHeight(120)

        self.holds_list = QListWidget()
        self.holds_list.setMinimumHeight(160)

        outer, content_layout = make_scroll_page(
            tr('فروش سریع / POS'),
            tr('مرحله ۲۲: تخفیف کلی، نگه\u200cداشتن فروش، بازیابی فروش، کلیدهای میانبر و باز کردن فیش HTML.'),
            min_width=1320,
        )

        header_group = QGroupBox(tr('اطلاعات فروش'))
        header_grid = QGridLayout(header_group)
        header_grid.setHorizontalSpacing(16)
        header_grid.setVerticalSpacing(10)
        add_labeled_widget(header_grid, 0, 0, tr('تاریخ'), self.sale_date)
        add_labeled_widget(header_grid, 0, 1, tr('مشتری'), self.party_combo)
        add_labeled_widget(header_grid, 0, 2, tr('انبار'), self.warehouse_combo)
        add_labeled_widget(header_grid, 2, 0, tr('صندوق/بانک'), self.cash_bank_combo)
        add_labeled_widget(header_grid, 2, 1, tr('شرح'), self.description)
        for col in range(3):
            header_grid.setColumnStretch(col, 1)

        search_group = QGroupBox(tr('جستجو و افزودن کالا'))
        search_grid = QGridLayout(search_group)
        add_labeled_widget(search_grid, 0, 0, tr('بارکد / کد / نام کالا  (F2)'), self.search_box)
        add_labeled_widget(search_grid, 0, 1, tr('تعداد'), self.qty_box)
        search_grid.addWidget(self.add_btn, 1, 2)
        search_grid.setColumnStretch(0, 3)
        search_grid.setColumnStretch(1, 1)

        lines_group = QGroupBox(tr('سبد فروش'))
        lines_layout = QVBoxLayout(lines_group)
        buttons = QHBoxLayout()
        for btn in [self.remove_btn, self.clear_btn, self.hold_btn, self.reload_btn]:
            buttons.addWidget(btn)
        buttons.addStretch()
        lines_layout.addLayout(buttons)
        lines_layout.addWidget(self.table)

        totals_group = QGroupBox(tr('تسویه'))
        totals_grid = QGridLayout(totals_group)
        totals_grid.addWidget(self.gross_label, 0, 0)
        totals_grid.addWidget(self.discount_label, 0, 1)
        totals_grid.addWidget(self.net_label, 0, 2)
        add_labeled_widget(totals_grid, 1, 0, tr('تخفیف کلی'), self.global_discount)
        add_labeled_widget(totals_grid, 1, 1, tr('مبلغ دریافتی'), self.received_amount)
        totals_grid.addWidget(self.change_label, 2, 0, 1, 2)
        totals_grid.addWidget(self.checkout_btn, 2, 2)
        totals_grid.addWidget(self.open_receipt_btn, 3, 2)

        result_group = QGroupBox(tr('نتیجه ثبت و مسیر فیش'))
        result_layout = QVBoxLayout(result_group)
        result_layout.addWidget(self.result_box)

        holds_group = QGroupBox(tr('فروش\u200cهای نگه\u200cداشته\u200cشده'))
        holds_layout = QVBoxLayout(holds_group)
        holds_buttons = QHBoxLayout()
        holds_buttons.addWidget(self.load_hold_btn)
        holds_buttons.addWidget(self.delete_hold_btn)
        holds_buttons.addStretch()
        holds_layout.addLayout(holds_buttons)
        holds_layout.addWidget(self.holds_list)

        lower_splitter = QSplitter(Qt.Orientation.Horizontal)
        lower_splitter.addWidget(result_group)
        lower_splitter.addWidget(holds_group)
        lower_splitter.setSizes([760, 420])

        content_layout.addWidget(header_group)
        content_layout.addWidget(self.shift_label)
        content_layout.addWidget(search_group)
        content_layout.addWidget(lines_group)
        content_layout.addWidget(totals_group)
        content_layout.addWidget(lower_splitter)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_base_data()
        self.update_shift_label()
        self.load_holds()
        self.setup_shortcuts()

    def setup_shortcuts(self) -> None:
        QShortcut(QKeySequence("F2"), self, activated=lambda: self.search_box.setFocus())
        QShortcut(QKeySequence("F4"), self, activated=self.checkout)
        QShortcut(QKeySequence("F8"), self, activated=self.clear_sale_only)
        QShortcut(QKeySequence("Delete"), self, activated=self.remove_selected)

    def load_base_data(self) -> None:
        parties = [p for p in list_parties(active_only=True) if p["party_type"] in ("customer", "general")]
        set_combo_items(self.party_combo, parties, ("code", "name"), kind="party")
        set_combo_items(self.warehouse_combo, list_warehouses(active_only=True), ("code", "title"), kind="warehouse")
        set_combo_items(self.cash_bank_combo, list_cash_bank_accounts(True), ("code", "title"), kind="cashbank")

        self.products = []
        self.update_shift_label()
        for p in list_products(active_only=True):
            if p["item_type"] not in ("goods", "service"):
                continue
            self.products.append(ProductCacheItem(
                id=int(p["id"]),
                code=str(p["code"]),
                title=str(p["title"]),
                unit=str(p["unit"]),
                barcode=str(p.get("barcode") or ""),
                sale_price=float(p.get("sale_price") or 0),
                stock_tracking=int(p.get("stock_tracking") or 0),
            ))

    def update_shift_label(self) -> None:
        try:
            shift = get_active_shift()
            if shift:
                self.shift_label.setText(''.join([tr('شیفت فعال: '), f"{shift['shift_no']}", ' | ', f"{shift['display_name']}", tr(' | شروع: '), f"{shift['opened_at']}"]))
            else:
                self.shift_label.setText(tr('هشدار: هیچ شیفت صندوق بازی برای این کاربر وجود ندارد.'))
        except Exception:
            self.shift_label.setText(tr('شیفت فعال: نامشخص'))

    def load_holds(self) -> None:
        self.holds_list.clear()
        for hold in list_held_sales():
            total = hold.get("totals", {}).get("net", 0)
            item = QListWidgetItem(f"{hold.get('created_at', '-')} | {hold.get('title', '-')} | {format_money(total)}")
            item.setData(Qt.ItemDataRole.UserRole, hold)
            self.holds_list.addItem(item)

    def find_product(self, term: str) -> ProductCacheItem | None:
        t = term.strip().lower()
        if not t:
            return None
        for p in self.products:
            if p.barcode and p.barcode.lower() == t:
                return p
        for p in self.products:
            if p.code.lower() == t:
                return p
        for p in self.products:
            if t in p.title.lower() or t in p.code.lower() or (p.barcode and t in p.barcode.lower()):
                return p
        return None

    def add_by_search(self) -> None:
        product = self.find_product(self.search_box.text())
        if not product:
            QMessageBox.warning(self, tr('کالا پیدا نشد'), tr('هیچ کالا/خدمتی با این بارکد، کد یا عنوان پیدا نشد.'))
            self.search_box.selectAll()
            return

        qty = parse_float(self.qty_box.text() or "1")
        if qty <= 0:
            qty = 1

        existing = self.find_row_by_product(product.id)
        if existing >= 0:
            current_qty = parse_float(self.cell(existing, self.COL_QTY))
            self.set_cell(existing, self.COL_QTY, str(current_qty + qty))
        else:
            self.add_product_row(product, qty)

        self.search_box.clear()
        self.qty_box.setText("1")
        self.search_box.setFocus()
        self.recalculate()

    def find_row_by_product(self, product_id: int) -> int:
        for row in range(self.table.rowCount()):
            if self.cell(row, self.COL_PRODUCT_ID) == str(product_id):
                return row
        return -1

    def add_product_row(self, product: ProductCacheItem, qty: float) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)

        stock_text = "-"
        warehouse_id = current_combo_id(self.warehouse_combo)
        if product.stock_tracking and warehouse_id:
            stock_text = format_money(current_stock_balance(warehouse_id, product.id))

        values = [
            str(product.id),
            product.code,
            product.title,
            str(qty),
            product.unit,
            str(product.sale_price),
            "0",
            "0",
            stock_text,
        ]
        self._updating = True
        try:
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col == self.COL_TITLE:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                else:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, col, item)
        finally:
            self._updating = False

    def cell(self, row: int, col: int) -> str:
        item = self.table.item(row, col)
        return item.text().strip() if item else ""

    def set_cell(self, row: int, col: int, value: str) -> None:
        item = self.table.item(row, col)
        if item is None:
            item = QTableWidgetItem()
            self.table.setItem(row, col, item)
        item.setText(str(value))

    def remove_selected(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)
            self.recalculate()

    def clear_sale_only(self) -> None:
        self.table.setRowCount(0)
        self.received_amount.setText("0")
        self.global_discount.setText("0")
        self.recalculate()

    def collect_raw_rows(self) -> list[dict]:
        rows = []
        for row in range(self.table.rowCount()):
            rows.append({
                "product_id": int(self.cell(row, self.COL_PRODUCT_ID)),
                "code": self.cell(row, self.COL_CODE),
                "title": self.cell(row, self.COL_TITLE),
                "quantity": parse_float(self.cell(row, self.COL_QTY)),
                "unit": self.cell(row, self.COL_UNIT),
                "unit_price": parse_float(self.cell(row, self.COL_PRICE)),
                "discount": parse_float(self.cell(row, self.COL_DISCOUNT)),
            })
        return rows

    def collect_lines(self, include_global_discount: bool = True) -> list[POSLineInput]:
        raw = self.collect_raw_rows()
        if not raw:
            return []

        global_discount = parse_float(self.global_discount.text() or "0") if include_global_discount else 0
        subtotal_before_global = sum(max(0.0, r["quantity"] * r["unit_price"] - r["discount"]) for r in raw)
        lines: list[POSLineInput] = []

        for r in raw:
            line_net_before = max(0.0, r["quantity"] * r["unit_price"] - r["discount"])
            extra_discount = 0.0
            if global_discount > 0 and subtotal_before_global > 0:
                extra_discount = global_discount * (line_net_before / subtotal_before_global)

            lines.append(POSLineInput(
                product_id=int(r["product_id"]),
                description="POS",
                quantity=float(r["quantity"]),
                unit_price=float(r["unit_price"]),
                discount=float(r["discount"] + extra_discount),
            ))
        return lines

    def recalculate(self) -> None:
        if self._updating:
            return

        gross = 0.0
        row_discount_total = 0.0
        net_before_global = 0.0

        self._updating = True
        try:
            for row in range(self.table.rowCount()):
                qty = parse_float(self.cell(row, self.COL_QTY))
                price = parse_float(self.cell(row, self.COL_PRICE))
                discount = parse_float(self.cell(row, self.COL_DISCOUNT))
                gross_line = qty * price
                net_line = gross_line - discount

                gross += gross_line
                row_discount_total += discount
                net_before_global += net_line

                net_item = QTableWidgetItem(format_money(net_line))
                net_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, self.COL_NET, net_item)
        finally:
            self._updating = False

        global_discount = parse_float(self.global_discount.text() or "0")
        if global_discount < 0:
            global_discount = 0
        net_total = max(0.0, net_before_global - global_discount)

        received = parse_float(self.received_amount.text() or "0")
        change = max(0.0, received - net_total)
        remaining = max(0.0, net_total - received)

        self.gross_label.setText(''.join([tr('ناخالص: '), f'{format_money(gross)}']))
        self.discount_label.setText(''.join([tr('تخفیف ردیف\u200cها: '), f'{format_money(row_discount_total)}', tr(' | تخفیف کلی: '), f'{format_money(global_discount)}']))
        self.net_label.setText(''.join([tr('قابل پرداخت: '), f'{format_money(net_total)}']))
        self.change_label.setText(''.join([tr('برگشتی: '), f'{format_money(change)}', tr(' | باقی\u200cمانده: '), f'{format_money(remaining)}']))

    def current_payload(self) -> dict:
        raw = self.collect_raw_rows()
        total_gross = sum(r["quantity"] * r["unit_price"] for r in raw)
        row_discount = sum(r["discount"] for r in raw)
        global_discount = parse_float(self.global_discount.text() or "0")
        net = max(0.0, total_gross - row_discount - global_discount)
        return {
            "sale_date": self.sale_date.text(),
            "party_id": current_combo_id(self.party_combo),
            "warehouse_id": current_combo_id(self.warehouse_combo),
            "cash_bank_id": current_combo_id(self.cash_bank_combo),
            "description": self.description.text(),
            "received_amount": parse_float(self.received_amount.text() or "0"),
            "global_discount": global_discount,
            "lines": raw,
            "totals": {
                "gross": total_gross,
                "row_discount": row_discount,
                "global_discount": global_discount,
                "net": net,
            },
        }

    def hold_current_sale(self) -> None:
        try:
            if self.table.rowCount() == 0:
                raise ValueError(tr('سبد فروش خالی است.'))
            payload = self.current_payload()
            path = save_held_sale(payload, self.description.text())
            QMessageBox.information(self, tr('نگه داشته شد'), ''.join([tr('فروش در فایل زیر ذخیره شد:\n'), f'{path}']))
            self.clear_sale_only()
            self.load_holds()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def selected_hold(self) -> dict | None:
        item = self.holds_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def restore_selected_hold(self) -> None:
        hold = self.selected_hold()
        if not hold:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک فروش نگه\u200cداشته\u200cشده را انتخاب کن.'))
            return
        try:
            data = load_held_sale(hold["_path"])
            self.restore_payload(data)
            QMessageBox.information(self, tr('بازیابی شد'), tr('فروش نگه\u200cداشته\u200cشده به سبد برگشت.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def delete_selected_hold(self) -> None:
        hold = self.selected_hold()
        if not hold:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک فروش نگه\u200cداشته\u200cشده را انتخاب کن.'))
            return
        try:
            delete_held_sale(hold["_path"])
            self.load_holds()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def restore_payload(self, data: dict) -> None:
        self.table.setRowCount(0)
        self.sale_date.setText(str(data.get("sale_date") or self.sale_date.text()))
        self.description.setText(str(data.get("description") or tr('فروش سریع POS')))
        self.received_amount.setText(str(data.get("received_amount") or "0"))
        self.global_discount.setText(str(data.get("global_discount") or "0"))

        for line in data.get("lines", []):
            product = self.product_by_id(int(line["product_id"]))
            if product:
                self.add_product_row(product, float(line.get("quantity") or 1))
                row = self.table.rowCount() - 1
                self.set_cell(row, self.COL_PRICE, str(line.get("unit_price") or product.sale_price))
                self.set_cell(row, self.COL_DISCOUNT, str(line.get("discount") or 0))
        self.recalculate()

    def product_by_id(self, product_id: int) -> ProductCacheItem | None:
        for p in self.products:
            if p.id == product_id:
                return p
        return None

    def checkout(self) -> None:
        try:
            if not get_active_shift():
                QMessageBox.warning(self, tr('هشدار شیفت'), tr('برای نظم صندوق بهتر است قبل از فروش، از مسیر مالی → شیفت صندوق یک شیفت باز کنی. فروش ادامه پیدا می\u200cکند.'))
            lines = self.collect_lines(include_global_discount=True)
            if not lines:
                raise ValueError(tr('سبد فروش خالی است.'))

            result = create_pos_sale(POSInput(
                sale_date=self.sale_date.text(),
                party_id=current_combo_id(self.party_combo) or 0,
                warehouse_id=current_combo_id(self.warehouse_combo) or 0,
                cash_bank_id=current_combo_id(self.cash_bank_combo),
                description=self.description.text(),
                received_amount=parse_float(self.received_amount.text() or "0"),
                lines=lines,
            ))
            self.last_result = result
            self.last_receipt_path = result["receipt_path"]

            result_text = (
                ''.join([tr('فروش سریع ثبت شد.\nشناسه فاکتور: '), f"{result['invoice_id']}", tr('\nشناسه دریافت/پرداخت: '), f"{result['receipt_payment_id'] or '-'}", tr('\nمبلغ فاکتور: '), f"{format_money(result['total_net'])}", tr('\nمبلغ دریافت\u200cشده: '), f"{format_money(result['paid_amount'])}", tr('\nبرگشتی: '), f"{format_money(result['change_amount'])}", tr('\nباقی\u200cمانده: '), f"{format_money(result['remaining_amount'])}", tr('\nفیش فروش: '), f"{result['receipt_path']}"])
            )

            self.clear_sale_only()
            self.result_box.setPlainText(result_text)
            QMessageBox.information(self, tr('ثبت شد'), tr('فروش سریع ثبت شد و فیش HTML ساخته شد.'))
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def open_last_receipt(self) -> None:
        if not self.last_receipt_path:
            QMessageBox.warning(self, tr('فیش'), tr('هنوز فیشی در این نشست ساخته نشده است.'))
            return
        path = Path(self.last_receipt_path)
        if not path.exists():
            QMessageBox.warning(self, tr('فیش'), tr('فایل فیش پیدا نشد.'))
            return
        webbrowser.open(path.as_uri())
