from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QGroupBox, QTextEdit
from PySide6.QtCore import Qt

from app.ui.layout_utils import make_scroll_page


ROADMAP_ROWS = [
    (tr('فاکتور فروش سریع'), tr('آماده اولیه'), "store/company", tr('بالا'), tr('فروشگاه\u200cها بدون فاکتور سریع محصول را نمی\u200cخرند.')),
    (tr('فاکتور خرید'), tr('آماده اولیه'), "store/company", tr('بالا'), tr('برای کنترل موجودی و بهای خرید ضروری است.')),
    (tr('انبار و موجودی'), tr('آماده اولیه'), "store/production", tr('بالا'), tr('مدیریت انبار یکی از نیازهای کلیدی نرم\u200cافزارهای حسابداری است.')),
    (tr('صندوق و بانک'), tr('آماده اولیه'), "all", tr('بالا'), tr('هسته عملیات مالی روزانه.')),
    (tr('چک\u200cهای دریافتی/پرداختی'), tr('آماده اولیه'), "store/company", tr('بالا'), tr('برای بازار ایران بسیار مهم است.')),
    (tr('گزارش سود و زیان'), tr('آماده اولیه'), "company", tr('بالا'), tr('برای مدیر کسب\u200cوکار ضروری است.')),
    (tr('خروجی Excel'), tr('آماده اولیه'), "all", tr('بالا'), tr('برای ارائه به حسابدار و مدیر لازم است.')),
    (tr('کاربران و نقش\u200cها'), tr('آماده اولیه'), "company/enterprise", tr('بالا'), tr('برای فروش نسخه چندکاربره ضروری است.')),
    (tr('لایسنس و Trial'), tr('آماده اولیه'), "commercial", tr('بالا'), tr('برای فروش محصول لازم است.')),
    (tr('مانده اشخاص'), tr('نیازمند توسعه'), "store/company", tr('خیلی بالا'), tr('باید در مرحله بعد ساخته شود.')),
    (tr('دفتر تفصیلی مشتری/فروشنده'), tr('نیازمند توسعه'), "company", tr('خیلی بالا'), tr('برای فروش جدی ضروری است.')),
    (tr('گزارش سود کالا'), tr('نیازمند توسعه'), "store", tr('خیلی بالا'), tr('برای نسخه فروشگاهی بسیار مهم است.')),
    (tr('بارکدخوان'), tr('آماده\u200cسازی نشده'), "store", tr('بالا'), tr('برای فروشگاه\u200cها مزیت رقابتی است.')),
    (tr('POS / کارتخوان'), tr('آماده\u200cسازی نشده'), "store", tr('بالا'), tr('برای فروشگاهی مهم است.')),
    (tr('مالیات و ارزش افزوده'), tr('آماده\u200cسازی نشده'), "company", tr('بالا'), tr('باید با قوانین جاری دقیق پیاده\u200cسازی شود.')),
    (tr('حقوق و دستمزد'), tr('آماده\u200cسازی نشده'), "company/production", tr('متوسط'), tr('برای نسخه\u200cهای پیشرفته.')),
    (tr('تولید و فرمول ساخت'), tr('آماده\u200cسازی نشده'), "production", tr('متوسط'), tr('برای نسخه تولیدی.')),
    (tr('پروژه و پیمانکاری'), tr('آماده\u200cسازی نشده'), "enterprise", tr('متوسط'), tr('برای نسخه پیمانکاری.')),
    (tr('نسخه موبایل'), tr('طراحی آینده'), "mobile", tr('متوسط'), tr('بعد از API و سرور محلی.')),
]


class ProductRoadmapPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        outer, content_layout = make_scroll_page(
            tr('نقشه محصول تجاری'),
            tr('این صفحه مسیر تبدیل نرم\u200cافزار به محصول قابل فروش را نشان می\u200cدهد.'),
            min_width=1150,
        )

        note = QTextEdit()
        note.setReadOnly(True)
        note.setMaximumHeight(130)
        note.setPlainText(
            tr('هدف این پروژه ساخت یک محصول مستقل تجاری است، نه کپی یک نرم\u200cافزار موجود.\nبرای فروش، فقط کدنویسی کافی نیست؛ باید نسخه\u200cبندی، لایسنس، گزارش\u200cهای مدیریتی، پشتیبانی، آموزش، نصب ساده و امنیت داده هم کامل شود.\nاولویت مرحله بعد: مانده اشخاص، دفتر تفصیلی مشتری/فروشنده و گزارش سود کالا.')
        )

        note_group = QGroupBox(tr('تحلیل تجاری'))
        note_layout = QVBoxLayout(note_group)
        note_layout.addWidget(note)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels([tr('قابلیت'), tr('وضعیت'), tr('نسخه هدف'), tr('اولویت'), tr('توضیح تجاری')])
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(520)

        group = QGroupBox("Feature Matrix")
        group_layout = QVBoxLayout(group)
        group_layout.addWidget(self.table)

        content_layout.addWidget(note_group)
        content_layout.addWidget(group)

        layout = QVBoxLayout(self)
        layout.addWidget(outer)

        self.load_data()

    def load_data(self) -> None:
        self.table.setRowCount(len(ROADMAP_ROWS))
        for r, row in enumerate(ROADMAP_ROWS):
            for c, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if c != 4 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)
        self.table.resizeColumnsToContents()
