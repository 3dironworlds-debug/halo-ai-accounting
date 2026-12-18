from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional
from app.db import connect
from app.core.money import to_money
from app.core.security import require_permission, get_current_user_id
from app.core.audit import log_action

@dataclass(frozen=True)
class JournalLineInput:
    account_code: str
    description: str
    debit: Decimal | float | int | str = 0
    credit: Decimal | float | int | str = 0
    party_id: Optional[int] = None

@dataclass(frozen=True)
class JournalInput:
    doc_date: str
    description: str
    lines: list[JournalLineInput]
    source_type: Optional[str] = None
    source_id: Optional[int] = None

def validate_journal(lines: list[JournalLineInput]) -> list[str]:
    errors = []
    if len(lines) < 2:
        errors.append("سند باید حداقل دو ردیف داشته باشد.")
    total_debit = sum(to_money(line.debit) for line in lines)
    total_credit = sum(to_money(line.credit) for line in lines)
    if total_debit <= 0 and total_credit <= 0:
        errors.append("سند نمی‌تواند بدون مبلغ باشد.")
    if total_debit != total_credit:
        errors.append(f"جمع بدهکار و بستانکار برابر نیست. بدهکار={total_debit} بستانکار={total_credit}")
    for index, line in enumerate(lines, start=1):
        debit = to_money(line.debit)
        credit = to_money(line.credit)
        if debit < 0 or credit < 0:
            errors.append(f"ردیف {index}: مبلغ منفی مجاز نیست.")
        if debit > 0 and credit > 0:
            errors.append(f"ردیف {index}: یک ردیف نمی‌تواند هم بدهکار و هم بستانکار باشد.")
        if debit == 0 and credit == 0:
            errors.append(f"ردیف {index}: مبلغ بدهکار یا بستانکار باید وارد شود.")
        if not line.account_code.strip():
            errors.append(f"ردیف {index}: کد حساب خالی است.")
    return errors

def create_journal(journal: JournalInput, status: str = "draft", conn_override=None) -> int:
    require_permission("post_journal")
    errors = validate_journal(journal.lines)
    if errors:
        raise ValueError("\n".join(errors))
    own_conn = conn_override is None
    conn = conn_override or connect()
    try:
        doc_no = int(conn.execute("SELECT COALESCE(MAX(doc_no), 0) + 1 AS n FROM journal_headers").fetchone()["n"])
        cur = conn.execute("""
            INSERT INTO journal_headers(doc_no, doc_date, description, status, source_type, source_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (doc_no, journal.doc_date.strip(), journal.description.strip(), status, journal.source_type, journal.source_id))
        header_id = int(cur.lastrowid)
        for line_no, line in enumerate(journal.lines, start=1):
            account = conn.execute("SELECT id FROM accounts WHERE code = ?", (line.account_code.strip(),)).fetchone()
            if account is None:
                raise ValueError(f"حساب با کد {line.account_code} پیدا نشد.")
            conn.execute("""
                INSERT INTO journal_lines(header_id, line_no, account_id, description, debit, credit, party_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                header_id, line_no, int(account["id"]), line.description.strip(),
                float(to_money(line.debit)), float(to_money(line.credit)), line.party_id
            ))
        log_action("create", "journal", header_id, {"status": status, "source_type": journal.source_type}, conn_override=conn)
        if own_conn:
            conn.commit()
        return header_id
    except Exception:
        if own_conn:
            conn.rollback()
        raise
    finally:
        if own_conn:
            conn.close()

def list_journals(limit: int = 100) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute("""
            SELECT h.*,
                   COALESCE(SUM(l.debit), 0) AS total_debit,
                   COALESCE(SUM(l.credit), 0) AS total_credit
            FROM journal_headers h
            LEFT JOIN journal_lines l ON l.header_id = h.id
            GROUP BY h.id
            ORDER BY h.doc_no DESC
            LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def get_journal_details(header_id: int) -> dict:
    conn = connect()
    try:
        header = conn.execute("SELECT * FROM journal_headers WHERE id = ?", (header_id,)).fetchone()
        if header is None:
            raise ValueError("سند پیدا نشد.")
        lines = conn.execute("""
            SELECT l.*, a.code AS account_code, a.title AS account_title, p.name AS party_name
            FROM journal_lines l
            JOIN accounts a ON a.id = l.account_id
            LEFT JOIN parties p ON p.id = l.party_id
            WHERE l.header_id = ?
            ORDER BY l.line_no
        """, (header_id,)).fetchall()
        return {"header": dict(header), "lines": [dict(r) for r in lines]}
    finally:
        conn.close()

def trial_balance() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute("""
            SELECT a.code, a.title, a.account_type,
                   COALESCE(SUM(l.debit), 0) AS debit,
                   COALESCE(SUM(l.credit), 0) AS credit,
                   COALESCE(SUM(l.debit), 0) - COALESCE(SUM(l.credit), 0) AS balance
            FROM accounts a
            LEFT JOIN journal_lines l ON l.account_id = a.id
            GROUP BY a.id
            ORDER BY a.code
        """).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def account_ledger(account_code: str | None = None) -> list[dict]:
    conn = connect()
    try:
        params = []
        where = ""
        if account_code:
            where = "WHERE a.code = ?"
            params.append(account_code)
        rows = conn.execute(f"""
            SELECT h.doc_no, h.doc_date, h.description AS header_description,
                   l.line_no, a.code AS account_code, a.title AS account_title,
                   l.description AS line_description, l.debit, l.credit,
                   p.name AS party_name, h.source_type
            FROM journal_lines l
            JOIN journal_headers h ON h.id = l.header_id
            JOIN accounts a ON a.id = l.account_id
            LEFT JOIN parties p ON p.id = l.party_id
            {where}
            ORDER BY a.code, h.doc_date, h.doc_no, l.line_no
        """, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def profit_loss() -> dict:
    conn = connect()
    try:
        revenue = float(conn.execute("""
            SELECT COALESCE(SUM(l.credit - l.debit), 0) AS amount
            FROM journal_lines l JOIN accounts a ON a.id = l.account_id
            WHERE a.account_type = 'revenue'
        """).fetchone()["amount"] or 0)
        expense = float(conn.execute("""
            SELECT COALESCE(SUM(l.debit - l.credit), 0) AS amount
            FROM journal_lines l JOIN accounts a ON a.id = l.account_id
            WHERE a.account_type = 'expense'
        """).fetchone()["amount"] or 0)
        return {"revenue": revenue, "expense": expense, "net_profit": revenue - expense}
    finally:
        conn.close()

def create_demo_journal_if_empty() -> None:
    conn = connect()
    try:
        count = int(conn.execute("SELECT COUNT(*) AS c FROM journal_headers").fetchone()["c"])
    finally:
        conn.close()
    if count > 0:
        return
    create_journal(JournalInput(
        doc_date="1405/01/01",
        description="ثبت نمونه افتتاحیه صندوق",
        lines=[
            JournalLineInput(account_code="1110", description="افزایش صندوق", debit=10000000, credit=0),
            JournalLineInput(account_code="3100", description="سرمایه اولیه", debit=0, credit=10000000),
        ],
    ), status="posted")


def lock_journal(header_id: int) -> None:
    require_permission("lock_journal")
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM journal_headers WHERE id = ?", (int(header_id),)).fetchone()
        if row is None:
            raise ValueError("سند پیدا نشد.")
        if row["locked_at"]:
            raise ValueError("این سند قبلاً قفل شده است.")

        conn.execute(
            """
            UPDATE journal_headers
            SET locked_at = CURRENT_TIMESTAMP, locked_by_user_id = ?
            WHERE id = ?
            """,
            (get_current_user_id(), int(header_id)),
        )
        conn.commit()
        log_action("lock", "journal", int(header_id), {"doc_no": row["doc_no"]})
    finally:
        conn.close()


def is_journal_locked(header_id: int) -> bool:
    conn = connect()
    try:
        row = conn.execute("SELECT locked_at FROM journal_headers WHERE id = ?", (int(header_id),)).fetchone()
        return bool(row and row["locked_at"])
    finally:
        conn.close()
