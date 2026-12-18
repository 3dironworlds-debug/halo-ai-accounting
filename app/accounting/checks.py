from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from app.db import connect
from app.accounting.journal import JournalInput, JournalLineInput, create_journal
from app.core.security import require_permission
from app.core.audit import log_action

AR_ACCOUNT = "1200"
AP_ACCOUNT = "2100"


@dataclass(frozen=True)
class CheckInput:
    check_no: str
    check_type: str
    issue_date: str
    due_date: str
    party_id: int
    cash_bank_id: Optional[int]
    bank_name: str
    branch_name: str
    amount: float
    description: str = ""


def validate_check(data: CheckInput) -> list[str]:
    errors: list[str] = []

    if data.check_type not in {"received", "paid"}:
        errors.append("نوع چک معتبر نیست. مقدار مجاز: received یا paid")

    if not data.check_no.strip():
        errors.append("شماره چک خالی است.")

    if not data.issue_date.strip():
        errors.append("تاریخ دریافت/صدور خالی است.")

    if not data.due_date.strip():
        errors.append("تاریخ سررسید خالی است.")

    if not data.party_id:
        errors.append("طرف حساب انتخاب نشده است.")

    if data.amount <= 0:
        errors.append("مبلغ چک باید مثبت باشد.")

    return errors


def create_check(data: CheckInput) -> int:
    require_permission("create_check")
    errors = validate_check(data)
    if errors:
        raise ValueError("\n".join(errors))

    conn = connect()
    try:
        party = conn.execute("SELECT id FROM parties WHERE id = ?", (int(data.party_id),)).fetchone()
        if party is None:
            raise ValueError("طرف حساب پیدا نشد.")

        if data.cash_bank_id:
            cb = conn.execute("SELECT id FROM cash_bank_accounts WHERE id = ?", (int(data.cash_bank_id),)).fetchone()
            if cb is None:
                raise ValueError("صندوق/بانک پیدا نشد.")

        cur = conn.execute(
            """
            INSERT INTO check_records(
                check_no, check_type, issue_date, due_date, party_id, cash_bank_id,
                bank_name, branch_name, amount, status, description
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (
                data.check_no.strip(),
                data.check_type,
                data.issue_date.strip(),
                data.due_date.strip(),
                int(data.party_id),
                int(data.cash_bank_id) if data.cash_bank_id else None,
                data.bank_name.strip(),
                data.branch_name.strip(),
                float(data.amount),
                data.description.strip(),
            ),
        )
        conn.commit()
        check_id = int(cur.lastrowid)
        log_action("create", "check", check_id, {"check_no": data.check_no, "amount": data.amount})
        return check_id
    finally:
        conn.close()


def list_checks(status: str | None = None, limit: int = 200) -> list[dict]:
    conn = connect()
    try:
        params: list = []
        where = ""
        if status and status != "all":
            where = "WHERE c.status = ?"
            params.append(status)

        rows = conn.execute(
            f"""
            SELECT
                c.*,
                p.code AS party_code,
                p.name AS party_name,
                cb.title AS cash_bank_title,
                j.doc_no AS journal_doc_no
            FROM check_records c
            JOIN parties p ON p.id = c.party_id
            LEFT JOIN cash_bank_accounts cb ON cb.id = c.cash_bank_id
            LEFT JOIN journal_headers j ON j.id = c.journal_header_id
            {where}
            ORDER BY c.due_date ASC, c.id DESC
            LIMIT ?
            """,
            (*params, int(limit)),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_check_details(check_id: int) -> dict:
    conn = connect()
    try:
        row = conn.execute(
            """
            SELECT
                c.*,
                p.code AS party_code,
                p.name AS party_name,
                p.party_type,
                cb.title AS cash_bank_title,
                cb.account_code AS cash_bank_account_code,
                j.doc_no AS journal_doc_no
            FROM check_records c
            JOIN parties p ON p.id = c.party_id
            LEFT JOIN cash_bank_accounts cb ON cb.id = c.cash_bank_id
            LEFT JOIN journal_headers j ON j.id = c.journal_header_id
            WHERE c.id = ?
            """,
            (int(check_id),),
        ).fetchone()
        if row is None:
            raise ValueError("چک پیدا نشد.")
        return dict(row)
    finally:
        conn.close()


def settle_check(check_id: int, settlement_date: str, cash_bank_id: Optional[int] = None) -> int:
    details = get_check_details(check_id)
    if details["status"] != "pending":
        raise ValueError("فقط چک در جریان قابل وصول/پاس کردن است.")

    conn = connect()
    try:
        actual_cash_bank_id = cash_bank_id or details.get("cash_bank_id")
        if not actual_cash_bank_id:
            raise ValueError("برای تسویه چک باید صندوق/بانک انتخاب شده باشد.")

        cb = conn.execute("SELECT * FROM cash_bank_accounts WHERE id = ?", (int(actual_cash_bank_id),)).fetchone()
        if cb is None:
            raise ValueError("صندوق/بانک پیدا نشد.")

        cash_account = cb["account_code"]
        amount = float(details["amount"])
        check_no = details["check_no"]

        if details["check_type"] == "received":
            status = "collected"
            source_desc = f"وصول چک دریافتی شماره {check_no}"
            lines = [
                JournalLineInput(cash_account, source_desc, amount, 0, details["party_id"]),
                JournalLineInput(AR_ACCOUNT, f"کاهش حساب دریافتنی بابت وصول چک {check_no}", 0, amount, details["party_id"]),
            ]
        else:
            status = "paid"
            source_desc = f"پاس شدن چک پرداختی شماره {check_no}"
            lines = [
                JournalLineInput(AP_ACCOUNT, f"کاهش حساب پرداختنی بابت پاس شدن چک {check_no}", amount, 0, details["party_id"]),
                JournalLineInput(cash_account, source_desc, 0, amount, details["party_id"]),
            ]

        journal_id = create_journal(
            JournalInput(
                doc_date=settlement_date.strip(),
                description=source_desc,
                source_type="check",
                source_id=int(check_id),
                lines=lines,
            ),
            status="posted",
            conn_override=conn,
        )

        conn.execute(
            """
            UPDATE check_records
            SET status = ?, settlement_date = ?, cash_bank_id = ?, journal_header_id = ?
            WHERE id = ?
            """,
            (status, settlement_date.strip(), int(actual_cash_bank_id), journal_id, int(check_id)),
        )
        conn.commit()
        log_action("settle", "check", int(check_id), {"journal_id": journal_id, "status": status})
        return journal_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def change_check_status(check_id: int, status: str) -> None:
    if status not in {"pending", "collected", "paid", "bounced", "cancelled"}:
        raise ValueError("وضعیت چک معتبر نیست.")

    conn = connect()
    try:
        conn.execute("UPDATE check_records SET status = ? WHERE id = ?", (status, int(check_id)))
        conn.commit()
    finally:
        conn.close()


def check_summary() -> dict:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT check_type, status, COUNT(*) AS count_items, COALESCE(SUM(amount), 0) AS total_amount
            FROM check_records
            GROUP BY check_type, status
            ORDER BY check_type, status
            """
        ).fetchall()
        return {"rows": [dict(row) for row in rows]}
    finally:
        conn.close()
