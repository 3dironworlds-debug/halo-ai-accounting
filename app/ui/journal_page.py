from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QLineEdit, QTextEdit, QMessageBox, QGroupBox, QGridLayout, QListWidget,
    QListWidgetItem, QTableWidgetItem, QSplitter
)
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHeaderView

from app.accounting.journal import JournalInput, JournalLineInput, create_journal, list_journals, get_journal_details
from app.ai.audit_service import audit_journal_with_ai
from app.core.money import format_money
from app.ui.layout_utils import make_scroll_page, add_labeled_widget


class JournalPage(QWidget):
    def __init__(self):
        super().__init__()
        self.current_header_id = None

        self.doc_date = QLineEdit("1405/01/01")
        self.description = QLineEdit()
        self.description.setPlaceholderText(tr('شرح سند'))

        self.lines_table = QTableWidget(4, 4)
        self.lines_table.setHorizontalHeaderLabels([tr('کد حساب'), tr('شرح ردیف'), tr('بدهکار'), tr('بستانکار')])
        self.lines_table.setAlternatingRowColors(True)
        self.lines_table.verticalHeader().setDefaultSectionSize(36)
        self.lines_table.setMinimumHeight(260)
        self.lines_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        self.add_row_btn = QPushButton(tr('افزودن ردیف'))
        self.add_row_btn.clicked.connect(lambda: self.lines_table.insertRow(self.lines_table.rowCount()))

        self.save_btn = QPushButton(tr('ثبت سند دستی'))
        self.save_btn.setObjectName("successButton")
        self.save_btn.clicked.connect(self.save_journal)

        self.ai_btn = QPushButton(tr('بررسی با AI'))
        self.ai_btn.clicked.connect(self.audit_current)

        self.refresh_btn = QPushButton(tr('لیست اسناد'))
        self.refresh_btn.clicked.connect(self.load_journals)

        self.journal_list = QListWidget()
        self.journal_list.itemClicked.connect(self.open_journal)

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setMinimumHeight(180)

        outer, content_layout = make_scroll_page(
            tr('اسناد حسابداری'),
            tr('این صفحه اسکرول\u200cپذیر و کارت\u200cمحور شده تا جدول و دکمه\u200cها در مانیتور کوچک فشرده نشوند.'),
            min_width=1180,
        )

        header_group = QGroupBox(tr('سربرگ سند'))
        header_grid = QGridLayout(header_group)
        header_grid.setHorizontalSpacing(16)
        header_grid.setVerticalSpacing(10)
        add_labeled_widget(header_grid, 0, 0, tr('تاریخ'), self.doc_date)
        add_labeled_widget(header_grid, 0, 1, tr('شرح'), self.description)
        header_grid.setColumnStretch(0, 1)
        header_grid.setColumnStretch(1, 2)

        lines_group = QGroupBox(tr('ردیف\u200cهای سند'))
        lines_layout = QVBoxLayout(lines_group)
        btn_grid = QGridLayout()
        for i, btn in enumerate([self.add_row_btn, self.save_btn, self.ai_btn, self.refresh_btn]):
            btn_grid.addWidget(btn, i // 2, i % 2)
        lines_layout.addLayout(btn_grid)
        lines_layout.addWidget(self.lines_table)

        bottom_group = QGroupBox(tr('اسناد ثبت\u200cشده و جزئیات'))
        bottom_layout = QVBoxLayout(bottom_group)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setMinimumHeight(260)
        splitter.addWidget(self.details)
        splitter.addWidget(self.journal_list)
        splitter.setSizes([760, 420])
        bottom_layout.addWidget(splitter)

        content_layout.addWidget(header_group)
        content_layout.addWidget(lines_group)
        content_layout.addWidget(bottom_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_journals()

    def _cell(self, row, col):
        item = self.lines_table.item(row, col)
        return item.text() if item else ""

    def collect_lines(self):
        lines = []
        for row in range(self.lines_table.rowCount()):
            code = self._cell(row, 0).strip()
            desc = self._cell(row, 1).strip()
            debit = self._cell(row, 2).strip() or "0"
            credit = self._cell(row, 3).strip() or "0"
            if not code and not desc and debit == "0" and credit == "0":
                continue
            lines.append(JournalLineInput(code, desc, debit, credit))
        return lines

    def save_journal(self):
        try:
            jid = create_journal(JournalInput(self.doc_date.text(), self.description.text(), self.collect_lines()), "posted")
            self.current_header_id = jid
            QMessageBox.information(self, tr('ثبت شد'), tr('سند ثبت شد.'))
            self.load_journals()
            self.show_journal(jid)
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def load_journals(self):
        self.journal_list.clear()
        for row in list_journals():
            src = f" | {row.get('source_type')}" if row.get("source_type") else ""
            item = QListWidgetItem(''.join([tr('سند '), f"{row['doc_no']}", ' | ', f"{row['doc_date']}", ' | ', f"{format_money(row['total_debit'])}", f'{src}']))
            item.setData(Qt.ItemDataRole.UserRole, row["id"])
            self.journal_list.addItem(item)

    def open_journal(self, item):
        self.current_header_id = int(item.data(Qt.ItemDataRole.UserRole))
        self.show_journal(self.current_header_id)

    def show_journal(self, jid):
        d = get_journal_details(jid)
        h = d["header"]
        lines = d["lines"]
        out = [
            ''.join([tr('شناسه داخلی سند: '), f"{h['id']}"]),
            ''.join([tr('شماره سند: '), f"{h['doc_no']}"]),
            ''.join([tr('تاریخ: '), f"{h['doc_date']}"]),
            ''.join([tr('منبع: '), f"{h.get('source_type') or '-'}"]),
            ''.join([tr('قفل شده: '), f"{h.get('locked_at') or '-'}"]),
            ''.join([tr('شرح: '), f"{h.get('description') or ''}"]),
            "",
            tr('ردیف\u200cها:'),
        ]
        for l in lines:
            out.append(
                ''.join([f"{l['line_no']}", '. ', f"{l['account_code']}", ' - ', f"{l['account_title']}", tr(' | بدهکار '), f"{format_money(l['debit'])}", tr(' | بستانکار '), f"{format_money(l['credit'])}", ' | ', f"{l.get('line_description') or l.get('description') or ''}"])
            )
        self.details.setPlainText("\n".join(out))

    def audit_current(self):
        if not self.current_header_id:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک سند را انتخاب یا ثبت کنید.'))
            return
        self.details.setPlainText(tr('در حال بررسی با AI...'))
        result = audit_journal_with_ai(self.current_header_id)
        self.show_journal(self.current_header_id)
        self.details.append(tr('\n\n--- نتیجه AI ---\n') + result.text)
