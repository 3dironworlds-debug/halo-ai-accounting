"""Render real application views in an isolated demo database; no personal data."""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import argparse

ROOT = Path(__file__).resolve().parents[1]

def child(language: str) -> None:
    sys.path.insert(0, str(ROOT))
    from PySide6.QtWidgets import QApplication
    from app.db import initialize_database
    from app.core.security import ensure_user_passwords, authenticate_user
    from app.accounting.journal import create_demo_journal_if_empty
    from app.i18n import layout_direction
    from app.ui.main_window import MainWindow
    from app.ui.theme import DARK_STYLE
    from app.ui.login_dialog import LoginDialog
    initialize_database()
    ensure_user_passwords()
    create_demo_journal_if_empty()
    authenticate_user('admin', 'admin123')
    app = QApplication([])
    app.setStyleSheet(DARK_STYLE)
    app.setLayoutDirection(layout_direction())
    out = ROOT / 'assets' / 'screenshots'
    out.mkdir(parents=True, exist_ok=True)
    login = LoginDialog()
    login.show()
    app.processEvents()
    assert login.grab().save(str(out / f'login-{language}.png'))
    login.close()
    win = MainWindow()
    win.show()
    app.processEvents()
    assert win.layoutDirection() == layout_direction()
    for key in ('dashboard', 'sales_invoice', 'pos', 'balance_sheet'):
        assert key in win.pages, key
        win.select_page(key)
        app.processEvents()
        assert win.stack.currentIndex() == win.pages[key]
        assert win.grab().save(str(out / f'{key}-{language}.png'))
    win.close()

if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--child':
        child(sys.argv[2])
    else:
        argparse.ArgumentParser(description=__doc__).parse_args()
        with tempfile.TemporaryDirectory(prefix='halo-screenshot-') as work:
            for lang in ('fa', 'en'):
                env = {**os.environ, 'HALO_DATA_DIR': str(Path(work) / lang), 'HALO_LANGUAGE': lang}
                if sys.platform == "win32":
                    env["QT_QPA_PLATFORM"] = "windows"
                    env["QT_QPA_FONTDIR"] = str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts")
                subprocess.run([sys.executable, str(Path(__file__).resolve()), '--child', lang], cwd=ROOT, env=env, check=True)
        print('Real demo screenshots saved under assets/screenshots/.')
