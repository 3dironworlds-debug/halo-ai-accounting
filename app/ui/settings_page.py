from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import QVBoxLayout, QGroupBox, QGridLayout, QLineEdit, QCheckBox, QPushButton, QMessageBox
from app.config import load_settings, save_settings
from app.ui.layout_utils import make_scroll_page, add_labeled_widget


class SettingsPage(QWidget := __import__("PySide6.QtWidgets").QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()

        self.company_name = QLineEdit(self.settings.company_name)
        self.fiscal_year = QLineEdit(self.settings.fiscal_year)
        self.ai_enabled = QCheckBox()
        self.ai_enabled.setChecked(self.settings.local_ai_enabled)
        self.ai_url = QLineEdit(self.settings.local_ai_base_url)
        self.ai_model = QLineEdit(self.settings.local_ai_model)

        outer, content_layout = make_scroll_page(
            tr('تنظیمات'),
            tr('تنظیمات عمومی برنامه و اتصال AI لوکال.'),
            min_width=900,
        )

        group = QGroupBox(tr('تنظیمات عمومی'))
        grid = QGridLayout(group)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(10)

        add_labeled_widget(grid, 0, 0, tr('نام شرکت'), self.company_name)
        add_labeled_widget(grid, 0, 1, tr('سال مالی'), self.fiscal_year)
        add_labeled_widget(grid, 2, 0, tr('آدرس API لوکال'), self.ai_url)
        add_labeled_widget(grid, 2, 1, tr('نام مدل'), self.ai_model)
        grid.addWidget(self.ai_enabled, 4, 0)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        self.save_btn = QPushButton(tr('ذخیره تنظیمات'))
        self.save_btn.setObjectName("successButton")
        self.save_btn.clicked.connect(self.save)

        content_layout.addWidget(group)
        content_layout.addWidget(self.save_btn)
        content_layout.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

    def save(self):
        self.settings.company_name = self.company_name.text().strip() or "Demo Company"
        self.settings.fiscal_year = self.fiscal_year.text().strip() or "1405"
        self.settings.local_ai_enabled = self.ai_enabled.isChecked()
        self.settings.local_ai_base_url = self.ai_url.text().strip()
        self.settings.local_ai_model = self.ai_model.text().strip() or "local-accounting-model"
        save_settings(self.settings)
        QMessageBox.information(self, tr('ذخیره شد'), tr('تنظیمات ذخیره شد.'))
