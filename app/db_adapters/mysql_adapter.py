from __future__ import annotations

"""
اسکلت اتصال آینده به MySQL/MariaDB در WAMP.

فعلاً برنامه روی SQLite اجرا می‌شود. در مرحله اتصال آنلاین، این فایل
به لایه Repository وصل می‌شود تا همین نرم‌افزار بتواند با دیتابیس WAMP کار کند.
"""


class MySQLConnectionConfig:
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 3306,
        database: str = "halo_accounting",
        user: str = "root",
        password: str = "",
        charset: str = "utf8mb4",
    ) -> None:
        self.host = host
        self.port = int(port)
        self.database = database
        self.user = user
        self.password = password
        self.charset = charset


def build_mysql_dsn(config: MySQLConnectionConfig) -> str:
    return (
        f"mysql://{config.user}:***@{config.host}:{config.port}/"
        f"{config.database}?charset={config.charset}"
    )


def explain_next_steps() -> list[str]:
    return [
        "نصب mysql-connector-python یا SQLAlchemy",
        "ساخت دیتابیس halo_accounting در phpMyAdmin",
        "تبدیل schema SQLite به MySQL",
        "ساخت Repository Layer مشترک برای SQLite و MySQL",
        "اضافه کردن انتخاب دیتابیس در تب تنظیمات",
        "ساخت API محلی برای نسخه موبایل",
    ]
