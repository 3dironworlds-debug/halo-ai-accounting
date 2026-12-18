from __future__ import annotations
from app.i18n import tr, tr_message, layout_direction

import sqlite3
from pathlib import Path

from app.config import DATA_DIR, DB_PATH


IMPORTANT_TABLES = [
    "accounts",
    "parties",
    "products",
    "warehouses",
    "invoice_headers",
    "invoice_lines",
    "journal_headers",
    "journal_lines",
    "receipts_payments",
    "check_records",
    "inventory_movements",
    "cash_bank_accounts",
    "app_users",
    "audit_trail",
    "pos_shifts",
]


def ensure_runtime_dirs() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dirs = {
        "data": DATA_DIR,
        "exports": DATA_DIR / "exports",
        "prints": DATA_DIR / "prints",
        "backups": DATA_DIR / "backups",
        "pos_holds": DATA_DIR / "pos_holds",
    }
    for path in dirs.values():
        path.mkdir(parents=True, exist_ok=True)
    return dirs


def sqlite_health_check() -> dict:
    ensure_runtime_dirs()
    result = {
        "database_path": str(DB_PATH),
        "database_exists": DB_PATH.exists(),
        "integrity": "not_checked",
        "table_counts": {},
        "errors": [],
    }

    if not DB_PATH.exists():
        result["errors"].append(tr('فایل دیتابیس هنوز ساخته نشده است.'))
        return result

    try:
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        try:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            result["integrity"] = integrity

            existing_tables = {
                row["name"]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }

            for table in IMPORTANT_TABLES:
                if table not in existing_tables:
                    result["table_counts"][table] = "missing"
                    continue
                count = conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"]
                result["table_counts"][table] = int(count)
        finally:
            conn.close()
    except Exception as exc:
        result["errors"].append(str(exc))

    return result


def format_health_report() -> str:
    check = sqlite_health_check()
    lines = [
        tr('گزارش سلامت دیتابیس'),
        "=" * 40,
        ''.join([tr('مسیر دیتابیس: '), f"{check['database_path']}"]),
        ''.join([tr('وجود دیتابیس: '), f"{(tr('بله') if check['database_exists'] else tr('خیر'))}"]),
        ''.join([tr('نتیجه integrity_check: '), f"{check['integrity']}"]),
        "",
        tr('تعداد رکوردهای مهم:'),
    ]

    for table, count in check["table_counts"].items():
        lines.append(f"- {table}: {count}")

    if check["errors"]:
        lines.append("")
        lines.append(tr('خطاها:'))
        for err in check["errors"]:
            lines.append(f"- {tr_message(err)}")
    else:
        lines.append("")
        lines.append(tr('خطای جدی گزارش نشده است.'))

    return "\n".join(lines)
