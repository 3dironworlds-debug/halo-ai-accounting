from __future__ import annotations

from app.db import connect
from app.accounting.journal import JournalInput, JournalLineInput, create_journal
from app.core.security import require_permission
from app.core.audit import log_action

OPENING_EQUITY_ACCOUNT = "3100"
INVENTORY_ACCOUNT = "1300"
RECEIVABLE_ACCOUNT = "1200"
PAYABLE_ACCOUNT = "2100"


def _require_positive_amount(amount: float) -> None:
    if float(amount or 0) <= 0:
        raise ValueError("مبلغ باید بزرگ‌تر از صفر باشد.")


def _require_date(entry_date: str) -> None:
    if not entry_date.strip():
        raise ValueError("تاریخ الزامی است.")


def _insert_entry(
    conn,
    entry_type: str,
    entry_date: str,
    entity_id: int | None,
    entity_code: str,
    entity_title: str,
    side: str,
    amount: float,
    quantity: float = 0,
    unit_cost: float = 0,
    journal_header_id: int | None = None,
    inventory_movement_id: int | None = None,
    description: str = "",
) -> int:
    cur = conn.execute(
        """
        INSERT INTO opening_balance_entries(
            entry_type, entry_date, entity_id, entity_code, entity_title, side,
            amount, quantity, unit_cost, journal_header_id, inventory_movement_id, description
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            entry_type,
            entry_date.strip(),
            entity_id,
            entity_code,
            entity_title,
            side,
            float(amount or 0),
            float(quantity or 0),
            float(unit_cost or 0),
            journal_header_id,
            inventory_movement_id,
            description.strip(),
        ),
    )
    return int(cur.lastrowid)


def _account_exists(conn, account_code: str) -> dict:
    row = conn.execute("SELECT * FROM accounts WHERE code = ?", (account_code.strip(),)).fetchone()
    if row is None:
        raise ValueError(f"حساب {account_code} پیدا نشد.")
    return dict(row)


def post_cash_bank_opening_balance(entry_date: str, cash_bank_id: int, amount: float, description: str = "") -> int:
    require_permission("post_journal")
    _require_date(entry_date)
    _require_positive_amount(amount)

    conn = connect()
    try:
        cb = conn.execute("SELECT * FROM cash_bank_accounts WHERE id = ?", (int(cash_bank_id),)).fetchone()
        if cb is None:
            raise ValueError("صندوق/بانک پیدا نشد.")

        desc = description.strip() or f"مانده اول دوره {cb['title']}"
        journal_id = create_journal(
            JournalInput(
                doc_date=entry_date.strip(),
                description=desc,
                source_type="opening_cash_bank",
                source_id=int(cash_bank_id),
                lines=[
                    JournalLineInput(cb["account_code"], desc, amount, 0),
                    JournalLineInput(OPENING_EQUITY_ACCOUNT, "طرف افتتاحیه", 0, amount),
                ],
            ),
            status="posted",
            conn_override=conn,
        )

        entry_id = _insert_entry(
            conn,
            "cash_bank",
            entry_date,
            int(cash_bank_id),
            cb["code"],
            cb["title"],
            "debit",
            amount,
            journal_header_id=journal_id,
            description=desc,
        )
        conn.commit()
        log_action("create", "opening_balance", entry_id, {"type": "cash_bank", "journal_id": journal_id})
        return entry_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def post_party_opening_balance(
    entry_date: str,
    party_id: int,
    account_code: str,
    side: str,
    amount: float,
    description: str = "",
) -> int:
    require_permission("post_journal")
    _require_date(entry_date)
    _require_positive_amount(amount)
    if side not in {"debit", "credit"}:
        raise ValueError("سمت مانده باید بدهکار یا بستانکار باشد.")

    conn = connect()
    try:
        party = conn.execute("SELECT * FROM parties WHERE id = ?", (int(party_id),)).fetchone()
        if party is None:
            raise ValueError("شخص پیدا نشد.")
        account = _account_exists(conn, account_code)

        desc = description.strip() or f"مانده اول دوره شخص {party['name']}"
        if side == "debit":
            lines = [
                JournalLineInput(account_code, desc, amount, 0, int(party_id)),
                JournalLineInput(OPENING_EQUITY_ACCOUNT, "طرف افتتاحیه", 0, amount),
            ]
        else:
            lines = [
                JournalLineInput(OPENING_EQUITY_ACCOUNT, "طرف افتتاحیه", amount, 0),
                JournalLineInput(account_code, desc, 0, amount, int(party_id)),
            ]

        journal_id = create_journal(
            JournalInput(
                doc_date=entry_date.strip(),
                description=desc,
                source_type="opening_party",
                source_id=int(party_id),
                lines=lines,
            ),
            status="posted",
            conn_override=conn,
        )

        entry_id = _insert_entry(
            conn,
            "party",
            entry_date,
            int(party_id),
            party["code"],
            party["name"],
            side,
            amount,
            journal_header_id=journal_id,
            description=f"{desc} | حساب: {account['code']} - {account['title']}",
        )
        conn.commit()
        log_action("create", "opening_balance", entry_id, {"type": "party", "journal_id": journal_id})
        return entry_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def post_account_opening_balance(
    entry_date: str,
    account_code: str,
    side: str,
    amount: float,
    description: str = "",
) -> int:
    require_permission("post_journal")
    _require_date(entry_date)
    _require_positive_amount(amount)
    if side not in {"debit", "credit"}:
        raise ValueError("سمت مانده باید بدهکار یا بستانکار باشد.")
    if account_code.strip() == OPENING_EQUITY_ACCOUNT:
        raise ValueError("برای حساب سرمایه نمی‌توان همین حساب را همزمان به عنوان طرف افتتاحیه استفاده کرد.")

    conn = connect()
    try:
        account = _account_exists(conn, account_code)
        desc = description.strip() or f"مانده اول دوره حساب {account['title']}"

        if side == "debit":
            lines = [
                JournalLineInput(account_code, desc, amount, 0),
                JournalLineInput(OPENING_EQUITY_ACCOUNT, "طرف افتتاحیه", 0, amount),
            ]
        else:
            lines = [
                JournalLineInput(OPENING_EQUITY_ACCOUNT, "طرف افتتاحیه", amount, 0),
                JournalLineInput(account_code, desc, 0, amount),
            ]

        journal_id = create_journal(
            JournalInput(
                doc_date=entry_date.strip(),
                description=desc,
                source_type="opening_account",
                source_id=None,
                lines=lines,
            ),
            status="posted",
            conn_override=conn,
        )

        entry_id = _insert_entry(
            conn,
            "account",
            entry_date,
            None,
            account["code"],
            account["title"],
            side,
            amount,
            journal_header_id=journal_id,
            description=desc,
        )
        conn.commit()
        log_action("create", "opening_balance", entry_id, {"type": "account", "journal_id": journal_id})
        return entry_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def post_inventory_opening_balance(
    entry_date: str,
    warehouse_id: int,
    product_id: int,
    quantity: float,
    unit_cost: float,
    description: str = "",
) -> int:
    require_permission("post_journal")
    _require_date(entry_date)
    if float(quantity or 0) <= 0:
        raise ValueError("تعداد موجودی اول دوره باید بزرگ‌تر از صفر باشد.")
    if float(unit_cost or 0) <= 0:
        raise ValueError("بهای واحد باید بزرگ‌تر از صفر باشد.")

    amount = float(quantity) * float(unit_cost)

    conn = connect()
    try:
        warehouse = conn.execute("SELECT * FROM warehouses WHERE id = ?", (int(warehouse_id),)).fetchone()
        if warehouse is None:
            raise ValueError("انبار پیدا نشد.")

        product = conn.execute("SELECT * FROM products WHERE id = ?", (int(product_id),)).fetchone()
        if product is None:
            raise ValueError("کالا پیدا نشد.")
        if not int(product["stock_tracking"] or 0):
            raise ValueError("این کالا کنترل موجودی ندارد.")

        desc = description.strip() or f"موجودی اول دوره کالا {product['title']}"

        cur = conn.execute(
            """
            INSERT INTO inventory_movements(
                movement_date, warehouse_id, product_id, source_type, source_id,
                quantity_in, quantity_out, unit_cost, description
            )
            VALUES (?, ?, ?, 'opening_inventory', NULL, ?, 0, ?, ?)
            """,
            (
                entry_date.strip(),
                int(warehouse_id),
                int(product_id),
                float(quantity),
                float(unit_cost),
                desc,
            ),
        )
        movement_id = int(cur.lastrowid)

        journal_id = create_journal(
            JournalInput(
                doc_date=entry_date.strip(),
                description=desc,
                source_type="opening_inventory",
                source_id=movement_id,
                lines=[
                    JournalLineInput(INVENTORY_ACCOUNT, desc, amount, 0),
                    JournalLineInput(OPENING_EQUITY_ACCOUNT, "طرف افتتاحیه موجودی کالا", 0, amount),
                ],
            ),
            status="posted",
            conn_override=conn,
        )

        entry_id = _insert_entry(
            conn,
            "inventory",
            entry_date,
            int(product_id),
            product["code"],
            product["title"],
            "debit",
            amount,
            quantity=float(quantity),
            unit_cost=float(unit_cost),
            journal_header_id=journal_id,
            inventory_movement_id=movement_id,
            description=f"{desc} | انبار: {warehouse['code']} - {warehouse['title']}",
        )
        conn.commit()
        log_action("create", "opening_balance", entry_id, {"type": "inventory", "journal_id": journal_id, "movement_id": movement_id})
        return entry_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_opening_balance_entries(limit: int = 300) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT e.*, j.doc_no
            FROM opening_balance_entries e
            LEFT JOIN journal_headers j ON j.id = e.journal_header_id
            ORDER BY e.id DESC
            LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def opening_balance_summary() -> dict:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT entry_type, COUNT(*) AS count_items, COALESCE(SUM(amount), 0) AS total_amount
            FROM opening_balance_entries
            GROUP BY entry_type
            """
        ).fetchall()
        result = {row["entry_type"]: {"count": int(row["count_items"]), "amount": float(row["total_amount"] or 0)} for row in rows}
        result["total"] = {
            "count": sum(v["count"] for v in result.values()),
            "amount": sum(v["amount"] for v in result.values()),
        }
        return result
    finally:
        conn.close()
