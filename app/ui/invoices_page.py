from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget, QLineEdit, QTextEdit, QMessageBox, QGroupBox, QFormLayout, QSplitter, QListWidget, QListWidgetItem, QComboBox
from PySide6.QtCore import Qt
from app.accounting.parties import list_parties
from app.accounting.products import list_products
from app.accounting.inventory import list_warehouses
from app.accounting.invoices import InvoiceInput, InvoiceLineInput, create_sales_invoice, list_sales_invoices, get_invoice_details
from app.ai.audit_service import audit_invoice_with_ai
from app.core.money import parse_float, format_money
from app.ui.helpers import set_combo_items, current_combo_id


class InvoicesPage(QWidget):
    def __init__(self) -> None:
        super().__init__(); self.current_invoice_id = None; self.products_cache = []
        self.invoice_date = QLineEdit("1405/01/01"); self.party_combo = QComboBox(); self.warehouse_combo = QComboBox(); self.description = QLineEdit()
        self.lines_table = QTableWidget(4, 5); self.lines_table.setHorizontalHeaderLabels([tr('کد کالا/خدمت'), tr('شرح ردیف'), tr('تعداد'), tr('قیمت واحد'), tr('تخفیف')])
        self.add_row_btn = QPushButton(tr('افزودن ردیف')); self.add_row_btn.clicked.connect(lambda: self.lines_table.insertRow(self.lines_table.rowCount()))
        self.save_btn = QPushButton(tr('ثبت فاکتور و سند حسابداری')); self.save_btn.setObjectName("successButton"); self.save_btn.clicked.connect(self.save_invoice)
        self.ai_btn = QPushButton(tr('بررسی فاکتور با AI')); self.ai_btn.clicked.connect(self.audit_current)
        self.reload_btn = QPushButton(tr('بارگذاری اطلاعات پایه')); self.reload_btn.clicked.connect(self.load_base_data)
        self.refresh_btn = QPushButton(tr('لیست فاکتورها')); self.refresh_btn.clicked.connect(self.load_invoices)
        form = QFormLayout(); form.addRow(tr('تاریخ فاکتور'), self.invoice_date); form.addRow(tr('مشتری'), self.party_combo); form.addRow(tr('انبار'), self.warehouse_combo); form.addRow(tr('شرح'), self.description)
        group = QGroupBox(tr('سربرگ فاکتور فروش')); group.setLayout(form)
        hint = QLabel(tr('در ستون کد کالا/خدمت، کدهایی مثل P-001 یا S-001 وارد کن. اگر قیمت واحد خالی باشد، قیمت فروش پیش\u200cفرض کالا استفاده می\u200cشود.')); hint.setWordWrap(True)
        buttons = QHBoxLayout(); buttons.addWidget(self.add_row_btn); buttons.addWidget(self.save_btn); buttons.addWidget(self.ai_btn); buttons.addWidget(self.reload_btn); buttons.addWidget(self.refresh_btn); buttons.addStretch()
        self.invoice_list = QListWidget(); self.invoice_list.itemClicked.connect(self.open_invoice_from_item); self.details_text = QTextEdit(); self.details_text.setReadOnly(True)
        left = QWidget(); ll = QVBoxLayout(left); ll.addWidget(QLabel(tr('فاکتور فروش'))); ll.addWidget(group); ll.addWidget(hint); ll.addWidget(self.lines_table); ll.addLayout(buttons)
        right = QWidget(); rl = QVBoxLayout(right); rl.addWidget(QLabel(tr('فاکتورهای ثبت\u200cشده'))); rl.addWidget(self.invoice_list); rl.addWidget(QLabel(tr('جزئیات / نتیجه AI'))); rl.addWidget(self.details_text)
        splitter = QSplitter(Qt.Horizontal); splitter.addWidget(left); splitter.addWidget(right); splitter.setSizes([700, 500])
        layout = QVBoxLayout(self); layout.addWidget(splitter)
        self.load_base_data(); self.load_invoices()

    def load_base_data(self):
        parties = [p for p in list_parties(True) if p['party_type'] in ('customer', 'general')]
        set_combo_items(self.party_combo, parties, ('code', 'name'), kind="party")
        set_combo_items(self.warehouse_combo, list_warehouses(True), ('code', 'title'), kind="warehouse")
        self.products_cache = list_products(True)

    def _cell(self, row, col):
        item = self.lines_table.item(row, col); return item.text() if item else ""

    def product_id_by_code(self, code):
        for p in self.products_cache:
            if str(p['code']).lower() == code.strip().lower(): return int(p['id'])
        raise ValueError(''.join([tr('کالا/خدمت با کد '), f'{code}', tr(' پیدا نشد.')]))

    def default_price(self, pid):
        for p in self.products_cache:
            if int(p['id']) == int(pid): return float(p['sale_price'] or 0)
        return 0.0

    def collect_lines(self):
        lines = []
        for row in range(self.lines_table.rowCount()):
            code = self._cell(row,0).strip(); desc = self._cell(row,1).strip(); qty = self._cell(row,2).strip(); price = self._cell(row,3).strip(); discount = self._cell(row,4).strip()
            if not code and not desc and not qty and not price and not discount: continue
            pid = self.product_id_by_code(code)
            unit_price = parse_float(price) if price else self.default_price(pid)
            lines.append(InvoiceLineInput(pid, desc, parse_float(qty), unit_price, parse_float(discount)))
        return lines

    def save_invoice(self):
        try:
            party_id = current_combo_id(self.party_combo); warehouse_id = current_combo_id(self.warehouse_combo)
            if party_id is None: raise ValueError(tr('مشتری انتخاب نشده است.'))
            invoice_id = create_sales_invoice(InvoiceInput(self.invoice_date.text(), party_id, warehouse_id, self.description.text(), self.collect_lines()), post_journal=True, allow_negative_stock=False)
            self.current_invoice_id = invoice_id; QMessageBox.information(self, tr('ثبت شد'), tr('فاکتور و سند حسابداری ثبت شد.')); self.load_invoices(); self.show_invoice(invoice_id)
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا در ثبت فاکتور'), tr_message(exc))

    def load_invoices(self):
        self.invoice_list.clear()
        for row in list_sales_invoices():
            item = QListWidgetItem(''.join([tr('فاکتور '), f"{row['invoice_no']}", ' | ', f"{row['invoice_date']}", ' | ', f"{row['party_name']}", ' | ', f"{format_money(row['total_net'])}"])); item.setData(Qt.UserRole, row['id']); self.invoice_list.addItem(item)

    def open_invoice_from_item(self, item):
        self.current_invoice_id = int(item.data(Qt.UserRole)); self.show_invoice(self.current_invoice_id)

    def show_invoice(self, invoice_id):
        data = get_invoice_details(invoice_id); h = data['header']; lines = data['lines']
        out = [''.join([tr('شماره فاکتور: '), f"{h['invoice_no']}"]), ''.join([tr('تاریخ: '), f"{h['invoice_date']}"]), ''.join([tr('مشتری: '), f"{h['party_code']}", ' - ', f"{h['party_name']}"]), ''.join([tr('انبار: '), f"{h.get('warehouse_title') or '-'}"]), ''.join([tr('وضعیت: '), f"{h['status']}"]), ''.join([tr('شماره سند حسابداری: '), f"{h.get('journal_doc_no') or '-'}"]), ''.join([tr('شرح: '), f"{h.get('description') or ''}"]), "", ''.join([tr('جمع ناخالص: '), f"{format_money(h['total_gross'])}"]), ''.join([tr('جمع تخفیف: '), f"{format_money(h['total_discount'])}"]), ''.join([tr('جمع خالص: '), f"{format_money(h['total_net'])}"]), "", tr('ردیف\u200cها:')]
        for l in lines:
            out.append(''.join([f"{l['line_no']}", '. ', f"{l['product_code']}", ' - ', f"{l['product_title']}", tr(' | تعداد: '), f"{l['quantity']}", ' ', f"{l['unit']}", tr(' | قیمت: '), f"{format_money(l['unit_price'])}", tr(' | تخفیف: '), f"{format_money(l['discount'])}", tr(' | خالص: '), f"{format_money(l['net_amount'])}"]))
        self.details_text.setPlainText('\n'.join(out))

    def audit_current(self):
        if not self.current_invoice_id: QMessageBox.warning(self, tr('انتخاب فاکتور'), tr('ابتدا فاکتور را انتخاب یا ثبت کنید.')); return
        self.details_text.setPlainText(tr('در حال بررسی فاکتور با AI لوکال...'))
        result = audit_invoice_with_ai(self.current_invoice_id); self.show_invoice(self.current_invoice_id); self.details_text.append(tr('\n\n--- نتیجه AI ---\n')); self.details_text.append(result.text)
