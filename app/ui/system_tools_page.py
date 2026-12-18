from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

import webbrowser
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit,
    QGroupBox, QMessageBox
)

from app.accounting.system_tools import format_health_report, ensure_runtime_dirs
from app.ui.layout_utils import make_scroll_page


class SystemToolsPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setMinimumHeight(420)

        self.health_btn = QPushButton(tr('بررسی سلامت دیتابیس'))
        self.health_btn.setObjectName("successButton")
        self.health_btn.clicked.connect(self.run_health_check)

        self.open_data_btn = QPushButton(tr('باز کردن پوشه Data'))
        self.open_data_btn.clicked.connect(lambda: self.open_dir("data"))

        self.open_exports_btn = QPushButton(tr('باز کردن پوشه خروجی\u200cها'))
        self.open_exports_btn.clicked.connect(lambda: self.open_dir("exports"))

        self.open_prints_btn = QPushButton(tr('باز کردن پوشه چاپ\u200cها'))
        self.open_prints_btn.clicked.connect(lambda: self.open_dir("prints"))

        self.open_backups_btn = QPushButton(tr('باز کردن پوشه بکاپ'))
        self.open_backups_btn.clicked.connect(lambda: self.open_dir("backups"))

        outer, content_layout = make_scroll_page(
            tr('ابزارهای سیستم'),
            tr('این صفحه برای کارهای سیستمی، بررسی سلامت دیتابیس و دسترسی سریع به پوشه\u200cهای برنامه است.'),
            min_width=1050,
        )

        buttons_group = QGroupBox(tr('ابزارها'))
        row = QHBoxLayout(buttons_group)
        for btn in [self.health_btn, self.open_data_btn, self.open_exports_btn, self.open_prints_btn, self.open_backups_btn]:
            row.addWidget(btn)
        row.addStretch()

        result_group = QGroupBox(tr('خروجی ابزار'))
        result_layout = QVBoxLayout(result_group)
        result_layout.addWidget(self.output)

        content_layout.addWidget(buttons_group)
        content_layout.addWidget(result_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.run_health_check()

    def run_health_check(self) -> None:
        try:
            self.output.setPlainText(format_health_report())
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))

    def open_dir(self, key: str) -> None:
        try:
            dirs = ensure_runtime_dirs()
            path = Path(dirs[key])
            webbrowser.open(path.as_uri())
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
