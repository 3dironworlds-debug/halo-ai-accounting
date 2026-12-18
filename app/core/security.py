from __future__ import annotations

import base64
import hashlib
import hmac
import os
from typing import Optional

from app.db import connect

CURRENT_USER_ID = 1

ROLE_PERMISSIONS = {
    "admin": {
        "manage_users",
        "post_journal",
        "lock_journal",
        "create_invoice",
        "create_cashbank",
        "create_check",
        "export",
        "backup",
        "restore",
        "view_reports",
        "change_password",
        "manage_master_data",
        "cancel_operations",
    },
    "accountant": {
        "post_journal",
        "lock_journal",
        "create_invoice",
        "create_cashbank",
        "create_check",
        "export",
        "backup",
        "view_reports",
        "change_own_password",
        "manage_master_data",
        "cancel_operations",
    },
    "cashier": {
        "create_cashbank",
        "create_check",
        "view_reports",
        "change_own_password",
    },
    "viewer": {
        "view_reports",
        "change_own_password",
    },
}

PBKDF2_ITERATIONS = 240_000


def set_current_user(user_id: int) -> None:
    global CURRENT_USER_ID
    CURRENT_USER_ID = int(user_id)


def get_current_user_id() -> int:
    return int(CURRENT_USER_ID)


def hash_password(password: str, salt: bytes | None = None) -> str:
    if not password:
        raise ValueError("رمز عبور خالی است.")

    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    salt_b64 = base64.b64encode(salt).decode("ascii")
    digest_b64 = base64.b64encode(digest).decode("ascii")
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_b64}${digest_b64}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    if not password or not stored_hash:
        return False

    try:
        algorithm, iterations_text, salt_b64, digest_b64 = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False

        iterations = int(iterations_text)
        salt = base64.b64decode(salt_b64.encode("ascii"))
        expected = base64.b64decode(digest_b64.encode("ascii"))

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def ensure_user_passwords() -> None:
    defaults = {
        "admin": "admin123",
        "accountant": "accountant123",
        "cashier": "cashier123",
    }

    conn = connect()
    try:
        users = conn.execute("SELECT * FROM app_users").fetchall()
        for user in users:
            username = user["username"]
            if user["password_hash"]:
                continue

            password = defaults.get(username, f"{username}123")
            conn.execute(
                """
                UPDATE app_users
                SET password_hash = ?, must_change_password = 1
                WHERE id = ?
                """,
                (hash_password(password), int(user["id"])),
            )
        conn.commit()
    finally:
        conn.close()


def list_users(active_only: bool = True) -> list[dict]:
    conn = connect()
    try:
        query = "SELECT id, username, display_name, role, is_active, must_change_password, last_login_at, created_at FROM app_users"
        if active_only:
            query += " WHERE is_active = 1"
        query += " ORDER BY id"
        return [dict(row) for row in conn.execute(query).fetchall()]
    finally:
        conn.close()


def get_user(user_id: int | None = None) -> dict:
    uid = int(user_id or CURRENT_USER_ID)
    conn = connect()
    try:
        row = conn.execute(
            "SELECT id, username, display_name, role, is_active, must_change_password, last_login_at, created_at FROM app_users WHERE id = ?",
            (uid,),
        ).fetchone()
        if row is None:
            raise ValueError("کاربر پیدا نشد.")
        return dict(row)
    finally:
        conn.close()


def create_user(username: str, display_name: str, role: str, password: str = "") -> int:
    if role not in ROLE_PERMISSIONS:
        raise ValueError("نقش معتبر نیست.")
    if not username.strip() or not display_name.strip():
        raise ValueError("نام کاربری و نام نمایشی الزامی است.")
    if not password.strip():
        raise ValueError("رمز عبور الزامی است.")

    conn = connect()
    try:
        cur = conn.execute(
            """
            INSERT INTO app_users(username, display_name, role, password_hash, must_change_password, is_active)
            VALUES (?, ?, ?, ?, 0, 1)
            """,
            (username.strip(), display_name.strip(), role, hash_password(password)),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def set_user_password(user_id: int, new_password: str, must_change_password: bool = False) -> None:
    if int(user_id) != get_current_user_id():
        require_permission("change_password")
    else:
        if not (user_has_permission("change_own_password") or user_has_permission("change_password")):
            raise PermissionError("دسترسی تغییر رمز وجود ندارد.")

    if not new_password.strip():
        raise ValueError("رمز جدید خالی است.")

    conn = connect()
    try:
        conn.execute(
            """
            UPDATE app_users
            SET password_hash = ?, must_change_password = ?
            WHERE id = ?
            """,
            (hash_password(new_password), 1 if must_change_password else 0, int(user_id)),
        )
        conn.commit()
    finally:
        conn.close()


def authenticate_user(username: str, password: str) -> dict:
    username = username.strip()
    if not username:
        raise ValueError("نام کاربری خالی است.")

    conn = connect()
    try:
        row = conn.execute(
            """
            SELECT *
            FROM app_users
            WHERE username = ? AND is_active = 1
            """,
            (username,),
        ).fetchone()

        if row is None or not verify_password(password, row["password_hash"]):
            raise ValueError("نام کاربری یا رمز عبور اشتباه است.")

        conn.execute(
            "UPDATE app_users SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?",
            (int(row["id"]),),
        )
        conn.commit()

        user = dict(row)
        set_current_user(int(user["id"]))
        return get_user(int(user["id"]))
    finally:
        conn.close()


def user_has_permission(permission: str, user_id: int | None = None) -> bool:
    user = get_user(user_id)
    return permission in ROLE_PERMISSIONS.get(user["role"], set())


def require_permission(permission: str) -> None:
    if not user_has_permission(permission):
        user = get_user()
        raise PermissionError(f"کاربر {user['display_name']} با نقش {user['role']} دسترسی لازم ندارد: {permission}")
