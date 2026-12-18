DARK_STYLE = """

* {
    font-family: Segoe UI, Tahoma, Arial;
    font-size: 14px;
}

QMainWindow {
    background: #0B1120;
}

QWidget {
    background: #0B1120;
    color: #E5E7EB;
}

QFrame#topBar {
    background: #111827;
    border-bottom: 1px solid #243044;
}

QFrame#quickBar {
    background: #0F172A;
    border-bottom: 1px solid #243044;
}

QFrame#contentPanel {
    background: #111827;
    border: 1px solid #243044;
    border-radius: 14px;
}

QFrame#summaryCard {
    background: #111827;
    border: 1px solid #2B3A52;
    border-radius: 14px;
}

QMenuBar {
    background: #111827;
    color: #E5E7EB;
    padding: 4px 8px;
    border-bottom: 1px solid #243044;
}

QMenuBar::item {
    background: transparent;
    padding: 8px 14px;
    border-radius: 6px;
}

QMenuBar::item:selected {
    background: #1E293B;
}

QMenuBar::item:pressed {
    background: #2563EB;
}

QMenu {
    background: #111827;
    color: #F9FAFB;
    border: 1px solid #334155;
    padding: 8px;
}

QMenu::item {
    padding: 9px 34px 9px 28px;
    border-radius: 6px;
}

QMenu::item:selected {
    background: #2563EB;
    color: white;
}

QMenu::separator {
    height: 1px;
    background: #334155;
    margin: 6px 8px;
}

QLabel {
    color: #E5E7EB;
    background: transparent;
}

QLabel#appTitle {
    color: #F9FAFB;
    font-size: 21px;
    font-weight: 700;
}

QLabel#pageTitle {
    color: #F9FAFB;
    font-size: 19px;
    font-weight: 700;
}

QLabel#sectionTitle {
    color: #F9FAFB;
    font-size: 16px;
    font-weight: 700;
}

QLabel#mutedText {
    color: #94A3B8;
}

QLabel#metricTitle {
    color: #94A3B8;
    font-size: 13px;
}

QLabel#metricValue {
    color: #F9FAFB;
    font-size: 21px;
    font-weight: 700;
}

QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
    background: #0F172A;
    color: #F9FAFB;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 8px 10px;
    min-height: 28px;
    selection-background-color: #2563EB;
}

QTextEdit, QPlainTextEdit {
    min-height: 100px;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {
    border: 1px solid #3B82F6;
}

QComboBox::drop-down {
    border: none;
    width: 30px;
}

QComboBox QAbstractItemView {
    background: #111827;
    color: #F9FAFB;
    border: 1px solid #334155;
    selection-background-color: #2563EB;
}

QTableWidget {
    background: #0F172A;
    alternate-background-color: #111827;
    color: #F9FAFB;
    gridline-color: #253046;
    border: 1px solid #2B3A52;
    border-radius: 10px;
    selection-background-color: #1D4ED8;
    selection-color: #FFFFFF;
}

QTableWidget::item {
    padding: 6px;
    min-height: 26px;
}

QHeaderView::section {
    background: #111827;
    color: #CBD5E1;
    padding: 9px;
    border: none;
    border-left: 1px solid #2B3A52;
    border-bottom: 1px solid #2B3A52;
    font-weight: 600;
}

QListWidget {
    background: #0F172A;
    color: #F9FAFB;
    border: 1px solid #2B3A52;
    border-radius: 10px;
    padding: 6px;
}

QListWidget::item {
    padding: 9px;
    border-radius: 7px;
}

QListWidget::item:selected {
    background: #2563EB;
    color: white;
}

QPushButton {
    background: #2563EB;
    color: white;
    border: none;
    border-radius: 8px;
    padding: 9px 14px;
    font-weight: 600;
    min-height: 30px;
}

QPushButton:hover {
    background: #1D4ED8;
}

QPushButton:pressed {
    background: #1E40AF;
}

QPushButton#successButton {
    background: #16A34A;
}

QPushButton#successButton:hover {
    background: #15803D;
}

QPushButton#dangerButton {
    background: #DC2626;
}

QPushButton#dangerButton:hover {
    background: #B91C1C;
}

QPushButton#ghostButton {
    background: #1F2937;
    color: #E5E7EB;
    border: 1px solid #334155;
}



QToolButton#quickDropButton {
    background: #1F2937;
    color: #E5E7EB;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
    min-height: 30px;
}

QToolButton#quickDropButton:hover {
    background: #273449;
    border: 1px solid #3B82F6;
}

QToolButton#quickDropButton:pressed {
    background: #1E293B;
}

QToolButton#quickDropButton::menu-indicator {
    subcontrol-origin: padding;
    subcontrol-position: left center;
    left: 8px;
}

QGroupBox {
    background: #111827;
    border: 1px solid #2B3A52;
    border-radius: 12px;
    margin-top: 14px;
    padding: 14px;
    font-weight: 600;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 8px;
    color: #CBD5E1;
}


QTabWidget::pane {
    border: 1px solid #334155;
    background: #0F172A;
    border-radius: 10px;
    top: -1px;
}

QTabBar::tab {
    background: #1F2937;
    color: #E5E7EB;
    border: 1px solid #334155;
    border-bottom: none;
    padding: 10px 18px;
    margin-left: 4px;
    min-width: 110px;
    font-weight: 600;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}

QTabBar::tab:selected {
    background: #2563EB;
    color: #FFFFFF;
    border: 1px solid #3B82F6;
    border-bottom: none;
}

QTabBar::tab:hover:!selected {
    background: #273449;
    color: #F9FAFB;
}

QTabBar::tab:!selected {
    margin-top: 4px;
    color: #CBD5E1;
}

QScrollArea {
    border: none;
    background: transparent;
}

QScrollBar:vertical {
    background: #0F172A;
    width: 12px;
    margin: 0;
    border-radius: 6px;
}

QScrollBar::handle:vertical {
    background: #334155;
    min-height: 30px;
    border-radius: 6px;
}

QSplitter::handle {
    background: #1F2937;
}

QStatusBar {
    background: #0B1120;
    color: #94A3B8;
    border-top: 1px solid #1F2937;
}

QToolTip {
    background: #111827;
    color: #F9FAFB;
    border: 1px solid #334155;
    padding: 6px;
}

QLabel#dashboardStatValue {
    color: #F9FAFB;
    font-size: 18px;
    font-weight: 700;
    padding-top: 4px;
    padding-bottom: 8px;
}
"""
