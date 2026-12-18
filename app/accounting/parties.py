from __future__ import annotations

from app.db import connect
from app.core.security import require_permission
from app.core.audit import log_action

VALID_PARTY_TYPES = {"customer", "vendor", "employee", "general"}


def list_parties(active_only: bool = False) -> list[dict]:
    conn = connect()
    try:
        q = "SELECT * FROM parties"
        if active_only:
            q += " WHERE is_active = 1"
        q += " ORDER BY code"
        return [dict(r) for r in conn.execute(q).fetchall()]
    finally:
        conn.close()


def create_party(
    code: str,
    name: str,
    party_type: str,
    phone: str = "",
    mobile: str = "",
    address: str = "",
    national_id: str = "",
    economic_code: str = "",
    credit_limit: float = 0,
) -> int:
    require_permission("manage_master_data")
    if party_type not in VALID_PARTY_TYPES:
        raise ValueError("نوع شخص معتبر نیست.")
    if not code.strip() or not name.strip():
        raise ValueError("کد و نام شخص الزامی است.")

    conn = connect()
    try:
        cur = conn.execute(
            """
            INSERT INTO parties(code, name, party_type, phone, mobile, address, national_id, economic_code, credit_limit)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code.strip(),
                name.strip(),
                party_type,
                phone.strip(),
                mobile.strip(),
                address.strip(),
                national_id.strip(),
                economic_code.strip(),
                float(credit_limit or 0),
            ),
        )
        conn.commit()
        party_id = int(cur.lastrowid)
        log_action("create", "party", party_id, {"code": code.strip(), "name": name.strip(), "party_type": party_type})
        return party_id
    finally:
        conn.close()


def update_party(
    party_id: int,
    code: str,
    name: str,
    party_type: str,
    phone: str = "",
    mobile: str = "",
    address: str = "",
    national_id: str = "",
    economic_code: str = "",
    credit_limit: float = 0,
    is_active: bool = True,
) -> None:
    require_permission("manage_master_data")
    if party_type not in VALID_PARTY_TYPES:
        raise ValueError("نوع شخص معتبر نیست.")
    if not code.strip() or not name.strip():
        raise ValueError("کد و نام شخص الزامی است.")

    conn = connect()
    try:
        row = conn.execute("SELECT * FROM parties WHERE id = ?", (int(party_id),)).fetchone()
        if row is None:
            raise ValueError("شخص پیدا نشد.")

        conn.execute(
            """
            UPDATE parties
            SET code = ?, name = ?, party_type = ?, phone = ?, mobile = ?, address = ?,
                national_id = ?, economic_code = ?, credit_limit = ?, is_active = ?
            WHERE id = ?
            """,
            (
                code.strip(),
                name.strip(),
                party_type,
                phone.strip(),
                mobile.strip(),
                address.strip(),
                national_id.strip(),
                economic_code.strip(),
                float(credit_limit or 0),
                1 if is_active else 0,
                int(party_id),
            ),
        )
        conn.commit()
        log_action("update", "party", int(party_id), {"code": code.strip(), "name": name.strip()})
    finally:
        conn.close()


def deactivate_party(party_id: int) -> None:
    require_permission("manage_master_data")
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM parties WHERE id = ?", (int(party_id),)).fetchone()
        if row is None:
            raise ValueError("شخص پیدا نشد.")

        conn.execute("UPDATE parties SET is_active = 0 WHERE id = ?", (int(party_id),))
        conn.commit()
        log_action("deactivate", "party", int(party_id), {"code": row["code"], "name": row["name"]})
    finally:
        conn.close()
