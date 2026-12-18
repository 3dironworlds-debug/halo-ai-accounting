from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox,
    QGroupBox, QGridLayout, QTextEdit, QComboBox
)
from app.core.license_manager import (
    license_summary,
    apply_license,
    EDITION_FEATURES,
)
from app.ui.layout_utils import make_scroll_page, add_labeled_widget


class LicensePage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.status_box = QTextEdit()
        self.status_box.setReadOnly(True)
        self.status_box.setMinimumHeight(220)

        self.edition_combo = QComboBox()
        for key, data in EDITION_FEATURES.items():
            self.edition_combo.addItem(f"{key} - {tr(data['title'])}", key)

        self.customer_name = QLineEdit()
        self.expires_at = QLineEdit()
        self.expires_at.setPlaceholderText(tr('مثلاً 2027-06-06T00:00:00Z'))
        self.activation_code = QLineEdit()
        self.activation_code.setPlaceholderText(tr('کد فعال\u200cسازی'))

        self.refresh_btn = QPushButton(tr('به\u200cروزرسانی وضعیت لایسنس'))
        self.refresh_btn.clicked.connect(self.load_status)

        self.apply_btn = QPushButton(tr('ثبت و فعال\u200cسازی لایسنس'))
        self.apply_btn.setObjectName("successButton")
        self.apply_btn.clicked.connect(self.apply)

        outer, content_layout = make_scroll_page(
            tr('لایسنس و فعال\u200cسازی'),
            tr('برای فروش نرم\u200cافزار، این بخش وضعیت Trial، نسخه تجاری، Fingerprint و فعال\u200cسازی را مدیریت می\u200cکند.'),
            min_width=1000,
        )

        status_group = QGroupBox(tr('وضعیت فعلی'))
        status_layout = QVBoxLayout(status_group)
        status_layout.addWidget(self.status_box)
        status_layout.addWidget(self.refresh_btn)

        activation_group = QGroupBox(tr('فعال\u200cسازی'))
        grid = QGridLayout(activation_group)
        add_labeled_widget(grid, 0, 0, tr('نسخه'), self.edition_combo)
        add_labeled_widget(grid, 0, 1, tr('نام مشتری'), self.customer_name)
        add_labeled_widget(grid, 2, 0, tr('تاریخ انقضا'), self.expires_at)
        add_labeled_widget(grid, 2, 1, tr('کد فعال\u200cسازی'), self.activation_code)
        grid.addWidget(self.apply_btn, 4, 0, 1, 2)

        guide = QTextEdit()
        guide.setReadOnly(True)
        guide.setPlainText(
            tr('روش کار:\n1. Fingerprint مشتری را از همین صفحه بردار.\n2. روی سیستم خودت ابزار tools/license_generator.py را اجرا کن.\n3. edition، expires_at و activation_code خروجی را در این صفحه وارد کن.\n\nاین سیستم برای شروع فروش آفلاین است. برای فروش گسترده، فعال\u200cسازی آنلاین و امضای دیجیتال سمت سرور لازم می\u200cشود.')
        )

        guide_group = QGroupBox(tr('راهنمای فروش و فعال\u200cسازی'))
        guide_layout = QVBoxLayout(guide_group)
        guide_layout.addWidget(guide)

        content_layout.addWidget(status_group)
        content_layout.addWidget(activation_group)
        content_layout.addWidget(guide_group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_status()

    def load_status(self) -> None:
        s = license_summary()
        text = [
            ''.join([tr('وضعیت: '), f"{(tr('معتبر') if s['ok'] else tr('نامعتبر'))}"]),
            ''.join([tr('پیام: '), f"{s['message']}"]),
            ''.join([tr('نسخه: '), f"{s['edition']}", ' - ', f"{s['edition_title']}"]),
            ''.join([tr('مشتری: '), f"{s['customer_name']}"]),
            ''.join([tr('روزهای باقی\u200cمانده: '), f"{s['days_left']}"]),
            ''.join([tr('تاریخ صدور: '), f"{s['issued_at']}"]),
            ''.join([tr('تاریخ انقضا: '), f"{s['expires_at']}"]),
            f"Fingerprint: {s['fingerprint']}",
            f"Request Code: {s['request_code']}",
            ''.join([tr('مسیر فایل لایسنس: '), f"{s['license_path']}"]),
            "",
            "Features:",
            ", ".join(s["features"]),
        ]
        self.status_box.setPlainText("\n".join(text))

        index = self.edition_combo.findData(s["edition"])
        if index >= 0:
            self.edition_combo.setCurrentIndex(index)
        self.customer_name.setText(s["customer_name"])
        self.expires_at.setText(s["expires_at"])

    def apply(self) -> None:
        try:
            info = apply_license(
                edition=str(self.edition_combo.currentData()),
                customer_name=self.customer_name.text(),
                expires_at=self.expires_at.text(),
                activation_code=self.activation_code.text(),
            )
            QMessageBox.information(self, tr('فعال شد'), ''.join([tr('لایسنس نسخه '), f'{info.edition}', tr(' فعال شد.')]))
            self.load_status()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا'), tr_message(exc))
