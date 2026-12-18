from __future__ import annotations

import json
from typing import Any

from app.db import connect
from app.core.security import get_current_user_id


def log_action(action: str, entity_type: str, entity_id: int | None = None, details: dict[str, Any] | str | None = None, *, conn_override=None) -> None:
    if isinstance(details, dict):
        details_text = json.dumps(details, ensure_ascii=False)
    else:
        details_text = details or ""

    own_conn = conn_override is None
    conn = conn_override if conn_override is not None else connect()
    try:
        conn.execute(
            """
            INSERT INTO audit_trail(actor_user_id, action, entity_type, entity_id, details)
            VALUES (?, ?, ?, ?, ?)
            """,
            (get_current_user_id(), action, entity_type, entity_id, details_text),
        )
        if own_conn:
            conn.commit()
    finally:
        if own_conn:
            conn.close()


def list_audit_trail(limit: int = 300) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                a.*,
                u.username,
                u.display_name,
                u.role
            FROM audit_trail a
            LEFT JOIN app_users u ON u.id = a.actor_user_id
            ORDER BY a.id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
