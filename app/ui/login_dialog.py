from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction, get_language
from app.ui.language_switch import request_language_change

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QMessageBox, QFrame, QInputDialog
)
from PySide6.QtCore import Qt

from app.core.security import authenticate_user, set_user_password


class LoginDialog(QDialog):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(tr('ورود به Halo AI Accounting'))
        self.setModal(True)
        self.resize(520, 420)
        self.setMinimumSize(480, 400)
        self.setLayoutDirection(layout_direction())
        self.user = None
        self.restart_requested = False

        title = QLabel(tr('ورود به نرم\u200cافزار'))
        title.setObjectName("appTitle")
        title.setAlignment(Qt.AlignCenter)

        hint = QLabel(tr('نام کاربری و رمز عبور خود را وارد کنید.'))
        hint.setObjectName("mutedText")
        hint.setAlignment(Qt.AlignCenter)

        self.username = QLineEdit("admin")
        self.username.setPlaceholderText(tr('نام کاربری'))

        self.password = QLineEdit()
        self.password.setPlaceholderText(tr('رمز عبور'))
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.returnPressed.connect(self.login)

        default_hint = QLabel(tr('پیش\u200cفرض مرحله ۱۳: admin / admin123'))
        default_hint.setObjectName("mutedText")
        default_hint.setAlignment(Qt.AlignCenter)

        self.login_btn = QPushButton(tr('ورود'))
        self.login_btn.setObjectName("successButton")
        self.login_btn.clicked.connect(self.login)

        self.cancel_btn = QPushButton(tr('خروج'))
        self.cancel_btn.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addWidget(self.login_btn)
        buttons.addWidget(self.cancel_btn)

        card = QFrame()
        card.setObjectName("contentPanel")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(12)
        card_layout.addWidget(title)
        card_layout.addWidget(hint)
        card_layout.addWidget(QLabel(tr('نام کاربری')))
        card_layout.addWidget(self.username)
        card_layout.addWidget(QLabel(tr('رمز عبور')))
        card_layout.addWidget(self.password)
        card_layout.addWidget(default_hint)
        card_layout.addLayout(buttons)
        languages = QHBoxLayout()
        for code, text in (("fa", "فارسی"), ("en", "English")):
            btn = QPushButton(text)
            btn.setEnabled(code != get_language())
            btn.clicked.connect(lambda checked=False, lang=code: self.switch_language(lang))
            languages.addWidget(btn)
        card_layout.addLayout(languages)

        layout = QVBoxLayout(self)
        layout.addWidget(card)

    def switch_language(self, lang: str) -> None:
        if request_language_change(self, lang):
            self.restart_requested = True
            self.reject()

    def login(self) -> None:
        try:
            user = authenticate_user(self.username.text(), self.password.text())
            if user["must_change_password"]:
                if not self.change_initial_password(user):
                    self.user = None
                    self.password.clear()
                    return
            self.user = user
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, tr('خطا در ورود'), tr_message(exc))
            self.password.selectAll()
            self.password.setFocus()


    def change_initial_password(self, user):
        while True:
            password, ok = QInputDialog.getText(
                self,
                tr("\u062a\u063a\u06cc\u06cc\u0631 \u0627\u062c\u0628\u0627\u0631\u06cc \u0631\u0645\u0632 \u0639\u0628\u0648\u0631"),
                tr("\u0631\u0645\u0632 \u062c\u062f\u06cc\u062f \u0628\u0627 \u062d\u062f\u0627\u0642\u0644 \u06f1\u06f2 \u06a9\u0627\u0631\u0627\u06a9\u062a\u0631 \u0648\u0627\u0631\u062f \u06a9\u0646\u06cc\u062f."),
                QLineEdit.EchoMode.Password
            )
            if not ok:
                return False

            if (
                len(password.strip()) < 12
                or password == self.password.text()
                or password.casefold() in {
                    "admin123", "accountant123", "cashier123",
                    user["username"].casefold() + "123"
                }
            ):
                QMessageBox.warning(
                    self,
                    tr("\u062e\u0637\u0627 \u062f\u0631 \u0648\u0631\u0648\u062f"),
                    tr("\u0631\u0645\u0632 \u062c\u062f\u06cc\u062f \u0646\u0627\u0645\u0639\u062a\u0628\u0631 \u0627\u0633\u062a.")
                )
                continue

            confirm, ok = QInputDialog.getText(
                self,
                tr("\u062a\u063a\u06cc\u06cc\u0631 \u0627\u062c\u0628\u0627\u0631\u06cc \u0631\u0645\u0632 \u0639\u0628\u0648\u0631"),
                tr("\u0631\u0645\u0632 \u062c\u062f\u06cc\u062f \u0631\u0627 \u062f\u0648\u0628\u0627\u0631\u0647 \u0648\u0627\u0631\u062f \u06a9\u0646\u06cc\u062f."),
                QLineEdit.EchoMode.Password
            )
            if not ok:
                return False

            if password != confirm:
                QMessageBox.warning(
                    self,
                    tr("\u062e\u0637\u0627 \u062f\u0631 \u0648\u0631\u0648\u062f"),
                    tr("\u0631\u0645\u0632\u0647\u0627\u06cc \u0639\u0628\u0648\u0631 \u06cc\u06a9\u0633\u0627\u0646 \u0646\u06cc\u0633\u062a\u0646\u062f.")
                )
                continue

            set_user_password(
                int(user["id"]),
                password,
                must_change_password=False
            )
            user["must_change_password"] = 0
            return True
