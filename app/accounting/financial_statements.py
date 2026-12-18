from __future__ import annotations

import csv
from pathlib import Path
from app.config import DATA_DIR
from app.i18n import tr
from app.db import connect


ACCOUNT_TYPE_LABELS = {
    "asset": "دارایی",
    "liability": "بدهی",
    "equity": "سرمایه",
    "revenue": "درآمد",
    "expense": "هزینه",
}


def exports_dir() -> Path:
    out = DATA_DIR / "exports"
    out.mkdir(parents=True, exist_ok=True)
    return out


def export_rows_csv(filename: str, rows: list[dict]) -> Path:
    path = exports_dir() / filename
    fieldnames: list[str] = []
    for row in rows:
        for key in row.keys():
            if key not in fieldnames:
                fieldnames.append(key)
    if not fieldnames:
        fieldnames = ["empty"]

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def account_balances() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                a.id,
                a.code,
                a.title,
                a.account_type,
                a.level,
                COALESCE(SUM(l.debit), 0) AS debit,
                COALESCE(SUM(l.credit), 0) AS credit,
                COALESCE(SUM(l.debit), 0) - COALESCE(SUM(l.credit), 0) AS debit_balance,
                COALESCE(SUM(l.credit), 0) - COALESCE(SUM(l.debit), 0) AS credit_balance
            FROM accounts a
            LEFT JOIN journal_lines l ON l.account_id = a.id
            WHERE a.is_active = 1
            GROUP BY a.id
            ORDER BY a.code
            """
        ).fetchall()

        result = []
        for row in rows:
            d = dict(row)
            account_type = d["account_type"]
            if account_type in {"asset", "expense"}:
                normal_balance = float(d["debit_balance"] or 0)
                normal_side = "debit"
            else:
                normal_balance = float(d["credit_balance"] or 0)
                normal_side = "credit"

            d["account_type_label"] = tr(ACCOUNT_TYPE_LABELS.get(account_type, account_type))
            d["normal_balance"] = round(normal_balance, 2)
            d["normal_side"] = normal_side
            result.append(d)

        return result
    finally:
        conn.close()


def balance_sheet() -> dict:
    rows = account_balances()

    assets = [r for r in rows if r["account_type"] == "asset" and abs(float(r["normal_balance"] or 0)) > 0]
    liabilities = [r for r in rows if r["account_type"] == "liability" and abs(float(r["normal_balance"] or 0)) > 0]
    equity_accounts = [r for r in rows if r["account_type"] == "equity" and abs(float(r["normal_balance"] or 0)) > 0]
    revenues = [r for r in rows if r["account_type"] == "revenue"]
    expenses = [r for r in rows if r["account_type"] == "expense"]

    total_assets = sum(float(r["normal_balance"] or 0) for r in assets)
    total_liabilities = sum(float(r["normal_balance"] or 0) for r in liabilities)
    total_equity = sum(float(r["normal_balance"] or 0) for r in equity_accounts)
    total_revenue = sum(float(r["normal_balance"] or 0) for r in revenues)
    total_expense = sum(float(r["normal_balance"] or 0) for r in expenses)
    current_profit = total_revenue - total_expense

    equity_with_profit = total_equity + current_profit
    liabilities_plus_equity = total_liabilities + equity_with_profit
    difference = total_assets - liabilities_plus_equity

    bs_rows: list[dict] = []
    for group_name, group_rows in [
        ("دارایی‌ها", assets),
        ("بدهی‌ها", liabilities),
        ("حقوق صاحبان سرمایه", equity_accounts),
    ]:
        for r in group_rows:
            bs_rows.append({
                "group": tr(group_name),
                "code": r["code"],
                "title": r["title"],
                "account_type": r["account_type_label"],
                "debit": r["debit"],
                "credit": r["credit"],
                "balance": r["normal_balance"],
            })

    bs_rows.append({
        "group": tr("حقوق صاحبان سرمایه"),
        "code": "-",
        "title": tr("سود / زیان جاری"),
        "account_type": tr("نتیجه عملیات"),
        "debit": 0,
        "credit": 0,
        "balance": current_profit,
    })

    return {
        "rows": bs_rows,
        "total_assets": round(total_assets, 2),
        "total_liabilities": round(total_liabilities, 2),
        "total_equity": round(total_equity, 2),
        "total_revenue": round(total_revenue, 2),
        "total_expense": round(total_expense, 2),
        "current_profit": round(current_profit, 2),
        "equity_with_profit": round(equity_with_profit, 2),
        "liabilities_plus_equity": round(liabilities_plus_equity, 2),
        "difference": round(difference, 2),
        "is_balanced": abs(difference) < 0.01,
    }


def _parse_jalali_like_date(value: str) -> int | None:
    try:
        parts = str(value).replace("-", "/").split("/")
        if len(parts) < 3:
            return None
        y, m, d = [int(x) for x in parts[:3]]
        return y * 365 + m * 31 + d
    except Exception:
        return None


def _aging_bucket(as_of_date: str, last_date: str) -> tuple[str, int | None]:
    as_of = _parse_jalali_like_date(as_of_date)
    last = _parse_jalali_like_date(last_date)
    if as_of is None or last is None:
        return "نامشخص", None

    age = max(0, as_of - last)
    if age <= 30:
        return "0-30", age
    if age <= 60:
        return "31-60", age
    if age <= 90:
        return "61-90", age
    return "90+", age


def receivables_payables(as_of_date: str = "1405/01/01") -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                p.id AS party_id,
                p.code AS party_code,
                p.name AS party_name,
                p.party_type,
                COALESCE(SUM(l.debit), 0) AS debit,
                COALESCE(SUM(l.credit), 0) AS credit,
                COALESCE(SUM(l.debit), 0) - COALESCE(SUM(l.credit), 0) AS balance,
                MAX(h.doc_date) AS last_doc_date
            FROM parties p
            LEFT JOIN journal_lines l ON l.party_id = p.id
            LEFT JOIN journal_headers h ON h.id = l.header_id
            WHERE p.is_active = 1
            GROUP BY p.id
            ORDER BY ABS(COALESCE(SUM(l.debit), 0) - COALESCE(SUM(l.credit), 0)) DESC, p.code
            """
        ).fetchall()

        result = []
        for row in rows:
            d = dict(row)
            balance = float(d["balance"] or 0)
            if abs(balance) < 0.01:
                side = "zero"
                side_label = "تسویه"
                amount = 0.0
            elif balance > 0:
                side = "receivable"
                side_label = "دریافتنی"
                amount = balance
            else:
                side = "payable"
                side_label = "پرداختنی"
                amount = abs(balance)

            bucket, age_days = _aging_bucket(as_of_date, d.get("last_doc_date") or "")

            d["side"] = side
            d["side_label"] = side_label
            d["amount"] = round(amount, 2)
            d["age_days"] = age_days if age_days is not None else ""
            d["aging_bucket"] = bucket
            result.append(d)

        return result
    finally:
        conn.close()


def export_balance_sheet_csv() -> Path:
    data = balance_sheet()
    rows = list(data["rows"])
    rows.append({"group": "جمع", "code": "", "title": "جمع دارایی", "balance": data["total_assets"]})
    rows.append({"group": "جمع", "code": "", "title": "جمع بدهی", "balance": data["total_liabilities"]})
    rows.append({"group": "جمع", "code": "", "title": "حقوق صاحبان سرمایه با سود/زیان", "balance": data["equity_with_profit"]})
    rows.append({"group": "جمع", "code": "", "title": "اختلاف ترازنامه", "balance": data["difference"]})
    return export_rows_csv("balance_sheet.csv", rows)


def export_receivables_payables_csv(as_of_date: str) -> Path:
    safe_date = as_of_date.replace("/", "-").replace("\\", "-")
    return export_rows_csv(f"receivables_payables_{safe_date}.csv", receivables_payables(as_of_date))


def export_account_balances_csv() -> Path:
    return export_rows_csv("account_balances_review.csv", account_balances())
