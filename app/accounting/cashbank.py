from __future__ import annotations
from dataclasses import dataclass
from typing import Optional
from app.db import connect
from app.accounting.journal import JournalInput, JournalLineInput, create_journal
from app.core.security import require_permission
from app.core.audit import log_action

AR_ACCOUNT = "1200"
AP_ACCOUNT = "2100"
DEFAULT_EXPENSE_ACCOUNT = "5100"

@dataclass(frozen=True)
class RPInput:
    rp_type: str
    rp_date: str
    party_id: Optional[int]
    cash_bank_id: int
    amount: float
    description: str
    expense_account_code: Optional[str] = None

def list_cash_bank_accounts(active_only: bool = True) -> list[dict]:
    conn = connect()
    try:
        q = "SELECT * FROM cash_bank_accounts"
        if active_only:
            q += " WHERE is_active = 1"
        q += " ORDER BY code"
        return [dict(r) for r in conn.execute(q).fetchall()]
    finally:
        conn.close()

def create_cash_bank_account(code: str, title: str, kind: str, account_code: str, bank_name: str = "",
                             account_no: str = "", card_no: str = "", iban: str = "") -> int:
    if kind not in {"cash", "bank"}:
        raise ValueError("نوع حساب نقد/بانک معتبر نیست.")
    conn = connect()
    try:
        account = conn.execute("SELECT id FROM accounts WHERE code = ?", (account_code.strip(),)).fetchone()
        if account is None:
            raise ValueError("کد حساب حسابداری پیدا نشد.")
        cur = conn.execute("""
            INSERT INTO cash_bank_accounts(code, title, kind, account_code, bank_name, account_no, card_no, iban)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (code.strip(), title.strip(), kind, account_code.strip(), bank_name.strip(),
              account_no.strip(), card_no.strip(), iban.strip()))
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()

def validate_rp(rp: RPInput) -> list[str]:
    errors = []
    if rp.rp_type not in {"receipt_customer", "payment_vendor", "payment_expense"}:
        errors.append("نوع دریافت/پرداخت معتبر نیست.")
    if not rp.rp_date.strip():
        errors.append("تاریخ خالی است.")
    if not rp.cash_bank_id:
        errors.append("صندوق/بانک انتخاب نشده است.")
    if rp.amount <= 0:
        errors.append("مبلغ باید مثبت باشد.")
    if rp.rp_type in {"receipt_customer", "payment_vendor"} and not rp.party_id:
        errors.append("برای این نوع عملیات انتخاب شخص الزامی است.")
    return errors

def create_receipt_payment(rp: RPInput) -> int:
    require_permission("create_cashbank")
    errors = validate_rp(rp)
    if errors:
        raise ValueError("\n".join(errors))
    conn = connect()
    try:
        cb = conn.execute("SELECT * FROM cash_bank_accounts WHERE id = ?", (int(rp.cash_bank_id),)).fetchone()
        if cb is None:
            raise ValueError("صندوق/بانک پیدا نشد.")
        rp_no = int(conn.execute("SELECT COALESCE(MAX(rp_no), 0) + 1 AS n FROM receipts_payments").fetchone()["n"])
        cur = conn.execute("""
            INSERT INTO receipts_payments(rp_no, rp_type, rp_date, party_id, cash_bank_id, expense_account_code, amount, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (rp_no, rp.rp_type, rp.rp_date.strip(), rp.party_id, int(rp.cash_bank_id),
              rp.expense_account_code, float(rp.amount), rp.description.strip()))
        rp_id = int(cur.lastrowid)

        cash_account = cb["account_code"]
        if rp.rp_type == "receipt_customer":
            lines = [
                JournalLineInput(cash_account, f"دریافت از مشتری - رسید {rp_no}", rp.amount, 0, rp.party_id),
                JournalLineInput(AR_ACCOUNT, f"کاهش حساب دریافتنی مشتری - رسید {rp_no}", 0, rp.amount, rp.party_id),
            ]
            desc = f"ثبت دریافت از مشتری شماره {rp_no}"
        elif rp.rp_type == "payment_vendor":
            lines = [
                JournalLineInput(AP_ACCOUNT, f"کاهش حساب پرداختنی فروشنده - پرداخت {rp_no}", rp.amount, 0, rp.party_id),
                JournalLineInput(cash_account, f"پرداخت به فروشنده - پرداخت {rp_no}", 0, rp.amount, rp.party_id),
            ]
            desc = f"ثبت پرداخت به فروشنده شماره {rp_no}"
        else:
            exp_acc = (rp.expense_account_code or DEFAULT_EXPENSE_ACCOUNT).strip()
            lines = [
                JournalLineInput(exp_acc, f"پرداخت هزینه - سند {rp_no}", rp.amount, 0, rp.party_id),
                JournalLineInput(cash_account, f"پرداخت از صندوق/بانک - سند {rp_no}", 0, rp.amount, rp.party_id),
            ]
            desc = f"ثبت پرداخت هزینه شماره {rp_no}"

        journal_id = create_journal(JournalInput(
            doc_date=rp.rp_date,
            description=desc,
            source_type="receipt_payment",
            source_id=rp_id,
            lines=lines
        ), status="posted", conn_override=conn)

        conn.execute("UPDATE receipts_payments SET journal_header_id = ? WHERE id = ?", (journal_id, rp_id))
        conn.commit()
        log_action("create", "receipt_payment", rp_id, {"rp_type": rp.rp_type, "amount": rp.amount})
        return rp_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def list_receipts_payments(limit: int = 100) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute("""
            SELECT rp.*, p.name AS party_name, cb.title AS cash_bank_title, j.doc_no AS journal_doc_no
            FROM receipts_payments rp
            LEFT JOIN parties p ON p.id = rp.party_id
            JOIN cash_bank_accounts cb ON cb.id = rp.cash_bank_id
            LEFT JOIN journal_headers j ON j.id = rp.journal_header_id
            ORDER BY rp.rp_no DESC
            LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def get_rp_details(rp_id: int) -> dict:
    conn = connect()
    try:
        row = conn.execute("""
            SELECT rp.*, p.name AS party_name, cb.title AS cash_bank_title, cb.account_code, j.doc_no AS journal_doc_no
            FROM receipts_payments rp
            LEFT JOIN parties p ON p.id = rp.party_id
            JOIN cash_bank_accounts cb ON cb.id = rp.cash_bank_id
            LEFT JOIN journal_headers j ON j.id = rp.journal_header_id
            WHERE rp.id = ?
        """, (rp_id,)).fetchone()
        if row is None:
            raise ValueError("رسید/پرداخت پیدا نشد.")
        return dict(row)
    finally:
        conn.close()

def cash_bank_balance() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute("""
            SELECT cb.code, cb.title, cb.kind, cb.account_code,
                   COALESCE(SUM(l.debit), 0) AS debit,
                   COALESCE(SUM(l.credit), 0) AS credit,
                   COALESCE(SUM(l.debit), 0) - COALESCE(SUM(l.credit), 0) AS balance
            FROM cash_bank_accounts cb
            LEFT JOIN accounts a ON a.code = cb.account_code
            LEFT JOIN journal_lines l ON l.account_id = a.id
            GROUP BY cb.id
            ORDER BY cb.code
        """).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
