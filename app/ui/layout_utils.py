from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QScrollArea, QGroupBox, QGridLayout
)


DEFAULT_MIN_CONTENT_WIDTH = 1180


def make_scroll_page(title: str, hint: str, min_width: int = DEFAULT_MIN_CONTENT_WIDTH) -> tuple[QWidget, QVBoxLayout]:
    outer = QWidget()
    outer_layout = QVBoxLayout(outer)

    content = QWidget()
    content.setMinimumWidth(min_width)
    content_layout = QVBoxLayout(content)
    content_layout.setSpacing(10)

    title_label = QLabel(title)
    title_label.setObjectName("sectionTitle")
    hint_label = QLabel(hint)
    hint_label.setObjectName("mutedText")
    hint_label.setWordWrap(True)

    content_layout.addWidget(title_label)
    content_layout.addWidget(hint_label)

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(content)

    outer_layout.addWidget(scroll)
    return outer, content_layout


def add_labeled_widget(grid: QGridLayout, row: int, col: int, label: str, widget) -> None:
    label_widget = QLabel(label)
    label_widget.setObjectName("mutedText")
    grid.addWidget(label_widget, row, col)
    grid.addWidget(widget, row + 1, col)


def build_card(title: str) -> tuple[QGroupBox, QVBoxLayout]:
    group = QGroupBox(title)
    layout = QVBoxLayout(group)
    return group, layout
