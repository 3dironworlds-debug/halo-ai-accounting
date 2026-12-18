from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget,
    QListWidgetItem, QGroupBox, QMessageBox
)
from PySide6.QtCore import Qt

from app.config import load_settings, save_settings
from app.core.quick_menu import (
    available_quick_pages,
    page_title,
    page_group,
    DEFAULT_PINNED_QUICK_PAGES,
    normalize_quick_pins,
)
from app.ui.layout_utils import make_scroll_page


class QuickMenuSettingsPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.settings = load_settings()

        self.available_list = QListWidget()
        self.available_list.setMinimumHeight(440)
        self.available_list.itemDoubleClicked.connect(lambda _item: self.add_selected())

        self.pinned_list = QListWidget()
        self.pinned_list.setMinimumHeight(440)
        self.pinned_list.itemDoubleClicked.connect(lambda _item: self.remove_selected())

        self.add_btn = QPushButton(tr('افزودن ←'))
        self.add_btn.clicked.connect(self.add_selected)

        self.remove_btn = QPushButton(tr('→ حذف'))
        self.remove_btn.setObjectName("dangerButton")
        self.remove_btn.clicked.connect(self.remove_selected)

        self.up_btn = QPushButton(tr('بالا'))
        self.up_btn.clicked.connect(lambda: self.move_pinned(-1))

        self.down_btn = QPushButton(tr('پایین'))
        self.down_btn.clicked.connect(lambda: self.move_pinned(1))

        self.default_btn = QPushButton(tr('بازگردانی پیش\u200cفرض'))
        self.default_btn.clicked.connect(self.restore_default)

        self.clear_btn = QPushButton(tr('حذف همه'))
        self.clear_btn.setObjectName("dangerButton")
        self.clear_btn.clicked.connect(self.clear_pins)

        self.save_btn = QPushButton(tr('ذخیره علاقه\u200cمندی\u200cها'))
        self.save_btn.setObjectName("successButton")
        self.save_btn.clicked.connect(self.save)

        outer, content_layout = make_scroll_page(
            tr('تنظیم منوی سریع'),
            tr('آیتم\u200cهای پرکاربرد را به منوی علاقه\u200cمندی\u200cها اضافه کن. بعد از ذخیره، برنامه را یک بار ببند و باز کن.'),
            min_width=1150,
        )

        available_group = QGroupBox(tr('آیتم\u200cهای قابل افزودن'))
        available_layout = QVBoxLayout(available_group)
        available_layout.addWidget(QLabel(tr('با دوبار کلیک هم می\u200cتوانی اضافه کنی.')))
        available_layout.addWidget(self.available_list)

        pinned_group = QGroupBox(tr('علاقه\u200cمندی\u200cهای منوی سریع'))
        pinned_layout = QVBoxLayout(pinned_group)
        pinned_layout.addWidget(QLabel(tr('ترتیب این لیست داخل منوی علاقه\u200cمندی\u200cها اعمال می\u200cشود.')))
        pinned_layout.addWidget(self.pinned_list)

        middle_buttons = QVBoxLayout()
        for btn in [self.add_btn, self.remove_btn, self.up_btn, self.down_btn, self.default_btn, self.clear_btn]:
            middle_buttons.addWidget(btn)
        middle_buttons.addStretch()

        lists_row = QHBoxLayout()
        lists_row.addWidget(available_group, 2)
        lists_row.addLayout(middle_buttons)
        lists_row.addWidget(pinned_group, 2)

        save_row = QHBoxLayout()
        save_row.addStretch()
        save_row.addWidget(self.save_btn)

        content_layout.addLayout(lists_row)
        content_layout.addLayout(save_row)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_lists()

    def make_item(self, key: str) -> QListWidgetItem:
        item = QListWidgetItem(f"{page_group(key)} | {page_title(key)}")
        item.setData(Qt.ItemDataRole.UserRole, key)
        return item

    def pinned_keys(self) -> list[str]:
        keys = []
        for i in range(self.pinned_list.count()):
            keys.append(str(self.pinned_list.item(i).data(Qt.ItemDataRole.UserRole)))
        return keys

    def load_lists(self) -> None:
        self.available_list.clear()
        self.pinned_list.clear()

        pinned = normalize_quick_pins(getattr(self.settings, "quick_pinned_pages", []))

        for key in pinned:
            self.pinned_list.addItem(self.make_item(key))

        for key, title, group in available_quick_pages():
            item = QListWidgetItem(f"{group} | {title}")
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.available_list.addItem(item)

    def selected_available_key(self) -> str | None:
        item = self.available_list.currentItem()
        return str(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def selected_pinned_key(self) -> str | None:
        item = self.pinned_list.currentItem()
        return str(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def add_selected(self) -> None:
        key = self.selected_available_key()
        if not key:
            QMessageBox.warning(self, tr('انتخاب'), tr('ابتدا یک آیتم از سمت راست انتخاب کن.'))
            return
        if key in self.pinned_keys():
            QMessageBox.information(self, tr('تکراری'), tr('این آیتم قبلاً در علاقه\u200cمندی\u200cها وجود دارد.'))
            return
        self.pinned_list.addItem(self.make_item(key))

    def remove_selected(self) -> None:
        row = self.pinned_list.currentRow()
        if row >= 0:
            self.pinned_list.takeItem(row)

    def move_pinned(self, direction: int) -> None:
        row = self.pinned_list.currentRow()
        if row < 0:
            return
        new_row = row + direction
        if new_row < 0 or new_row >= self.pinned_list.count():
            return
        item = self.pinned_list.takeItem(row)
        self.pinned_list.insertItem(new_row, item)
        self.pinned_list.setCurrentRow(new_row)

    def restore_default(self) -> None:
        self.pinned_list.clear()
        for key in DEFAULT_PINNED_QUICK_PAGES:
            self.pinned_list.addItem(self.make_item(key))

    def clear_pins(self) -> None:
        self.pinned_list.clear()

    def save(self) -> None:
        self.settings.quick_pinned_pages = self.pinned_keys()
        save_settings(self.settings)
        QMessageBox.information(
            self,
            tr('ذخیره شد'),
            tr('علاقه\u200cمندی\u200cها ذخیره شد. برای بازسازی کامل نوار سریع، برنامه را یک بار ببند و باز کن.'),
        )
