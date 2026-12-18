from __future__ import annotations

from typing import Optional

from app.db import connect
from app.core.security import require_permission
from app.core.audit import log_action


VALID_ACCOUNT_TYPES = {"asset", "liability", "equity", "revenue", "expense"}


def list_accounts() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT a.*, p.code AS parent_code, p.title AS parent_title
            FROM accounts a
            LEFT JOIN accounts p ON p.id = a.parent_id
            ORDER BY a.code
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_account_by_code(code: str) -> dict | None:
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM accounts WHERE code = ?", (code,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def create_account(code: str, title: str, account_type: str, level: int, parent_code: Optional[str] = None) -> int:
    require_permission("manage_master_data")
    if account_type not in VALID_ACCOUNT_TYPES:
        raise ValueError("نوع حساب معتبر نیست.")
    if not code.strip():
        raise ValueError("کد حساب خالی است.")
    if not title.strip():
        raise ValueError("عنوان حساب خالی است.")

    conn = connect()
    try:
        parent_id = None
        if parent_code:
            parent = conn.execute("SELECT id FROM accounts WHERE code = ?", (parent_code.strip(),)).fetchone()
            if parent is None:
                raise ValueError(f"حساب والد پیدا نشد: {parent_code}")
            parent_id = int(parent["id"])

        cur = conn.execute(
            """
            INSERT INTO accounts(code, title, account_type, level, parent_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (code.strip(), title.strip(), account_type, int(level), parent_id),
        )
        conn.commit()
        account_id = int(cur.lastrowid)
        log_action("create", "account", account_id, {"code": code.strip(), "title": title.strip()})
        return account_id
    finally:
        conn.close()


def update_account(
    account_id: int,
    code: str,
    title: str,
    account_type: str,
    level: int,
    parent_code: Optional[str] = None,
    is_active: bool = True,
) -> None:
    require_permission("manage_master_data")
    if account_type not in VALID_ACCOUNT_TYPES:
        raise ValueError("نوع حساب معتبر نیست.")
    if not code.strip() or not title.strip():
        raise ValueError("کد و عنوان حساب الزامی است.")

    conn = connect()
    try:
        current = conn.execute("SELECT * FROM accounts WHERE id = ?", (int(account_id),)).fetchone()
        if current is None:
            raise ValueError("حساب پیدا نشد.")

        parent_id = None
        if parent_code:
            parent = conn.execute("SELECT id FROM accounts WHERE code = ? AND id <> ?", (parent_code.strip(), int(account_id))).fetchone()
            if parent is None:
                raise ValueError(f"حساب والد پیدا نشد: {parent_code}")
            parent_id = int(parent["id"])

        conn.execute(
            """
            UPDATE accounts
            SET code = ?, title = ?, account_type = ?, level = ?, parent_id = ?, is_active = ?
            WHERE id = ?
            """,
            (
                code.strip(),
                title.strip(),
                account_type,
                int(level),
                parent_id,
                1 if is_active else 0,
                int(account_id),
            ),
        )
        conn.commit()
        log_action("update", "account", int(account_id), {"code": code.strip(), "title": title.strip()})
    finally:
        conn.close()


def deactivate_account(account_id: int) -> None:
    require_permission("manage_master_data")
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM accounts WHERE id = ?", (int(account_id),)).fetchone()
        if row is None:
            raise ValueError("حساب پیدا نشد.")

        usage = conn.execute("SELECT COUNT(*) AS c FROM journal_lines WHERE account_id = ?", (int(account_id),)).fetchone()["c"]
        conn.execute("UPDATE accounts SET is_active = 0 WHERE id = ?", (int(account_id),))
        conn.commit()
        log_action("deactivate", "account", int(account_id), {"code": row["code"], "journal_usage": int(usage)})
    finally:
        conn.close()
