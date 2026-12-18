from PySide6.QtWidgets import QMessageBox
from app.i18n import tr, save_language, get_language


def request_language_change(parent, lang: str) -> bool:
    if lang == get_language():
        return False
    buttons = QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
    answer = QMessageBox.question(parent, tr('تغییر زبان'), tr('برنامه برای تغییر زبان دوباره اجرا می‌شود. تغییرات ذخیره‌نشده از دست می‌روند. ادامه می‌دهید؟'), buttons, QMessageBox.StandardButton.No)
    if answer != QMessageBox.StandardButton.Yes:
        return False
    try:
        save_language(lang)
    except OSError as exc:
        QMessageBox.warning(parent, tr('زبان ذخیره نشد'), str(exc))
        return False
    return True
