from __future__ import annotations

from app.db import connect


def list_numbering_settings() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute("SELECT * FROM numbering_settings ORDER BY entity_type").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def update_numbering_setting(entity_type: str, prefix: str, next_number: int, padding: int) -> None:
    if next_number < 1:
        raise ValueError("شماره بعدی باید مثبت باشد.")
    if padding < 1 or padding > 12:
        raise ValueError("طول شماره باید بین 1 تا 12 باشد.")

    conn = connect()
    try:
        conn.execute(
            """
            UPDATE numbering_settings
            SET prefix = ?, next_number = ?, padding = ?
            WHERE entity_type = ?
            """,
            (prefix.strip(), int(next_number), int(padding), entity_type),
        )
        conn.commit()
    finally:
        conn.close()


def preview_number(entity_type: str) -> str:
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM numbering_settings WHERE entity_type = ?", (entity_type,)).fetchone()
        if row is None:
            return ""
        return f"{row['prefix']}{int(row['next_number']):0{int(row['padding'])}d}"
    finally:
        conn.close()


def consume_number(entity_type: str, conn_override=None) -> str:
    own_conn = conn_override is None
    conn = conn_override or connect()
    try:
        row = conn.execute("SELECT * FROM numbering_settings WHERE entity_type = ?", (entity_type,)).fetchone()
        if row is None:
            return ""
        number = f"{row['prefix']}{int(row['next_number']):0{int(row['padding'])}d}"
        conn.execute(
            "UPDATE numbering_settings SET next_number = next_number + 1 WHERE entity_type = ?",
            (entity_type,),
        )
        if own_conn:
            conn.commit()
        return number
    finally:
        if own_conn:
            conn.close()
