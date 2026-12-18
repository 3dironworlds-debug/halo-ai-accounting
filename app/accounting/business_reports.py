from __future__ import annotations

import csv
from pathlib import Path

from app.config import DATA_DIR
from app.db import connect
from app.accounting.costing import product_profit_weighted_average, export_product_profit_weighted_average_csv


def ensure_report_export_dir() -> Path:
    out = DATA_DIR / "exports"
    out.mkdir(parents=True, exist_ok=True)
    return out


def export_rows_csv(filename: str, rows: list[dict]) -> Path:
    path = ensure_report_export_dir() / filename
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


def party_balances() -> list[dict]:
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
                CASE
                    WHEN COALESCE(SUM(l.debit), 0) - COALESCE(SUM(l.credit), 0) > 0 THEN 'debit'
                    WHEN COALESCE(SUM(l.debit), 0) - COALESCE(SUM(l.credit), 0) < 0 THEN 'credit'
                    ELSE 'zero'
                END AS balance_side
            FROM parties p
            LEFT JOIN journal_lines l ON l.party_id = p.id
            GROUP BY p.id
            ORDER BY ABS(COALESCE(SUM(l.debit), 0) - COALESCE(SUM(l.credit), 0)) DESC, p.code
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def party_ledger(party_id: int) -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                h.doc_no,
                h.doc_date,
                h.description AS journal_description,
                h.source_type,
                a.code AS account_code,
                a.title AS account_title,
                l.line_no,
                l.description AS line_description,
                l.debit,
                l.credit,
                p.code AS party_code,
                p.name AS party_name,
                p.party_type
            FROM journal_lines l
            JOIN journal_headers h ON h.id = l.header_id
            JOIN accounts a ON a.id = l.account_id
            JOIN parties p ON p.id = l.party_id
            WHERE l.party_id = ?
            ORDER BY h.doc_date, h.doc_no, l.line_no
            """,
            (int(party_id),),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def party_list_for_combo() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT id, code, name, party_type
            FROM parties
            WHERE is_active = 1
            ORDER BY code
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def due_checks() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                c.id,
                c.check_no,
                c.check_type,
                c.issue_date,
                c.due_date,
                c.amount,
                c.status,
                c.bank_name,
                c.branch_name,
                c.description,
                p.code AS party_code,
                p.name AS party_name,
                cb.title AS cash_bank_title,
                j.doc_no AS journal_doc_no
            FROM check_records c
            JOIN parties p ON p.id = c.party_id
            LEFT JOIN cash_bank_accounts cb ON cb.id = c.cash_bank_id
            LEFT JOIN journal_headers j ON j.id = c.journal_header_id
            WHERE c.status = 'pending'
            ORDER BY c.due_date, c.id
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def product_profit_report() -> list[dict]:
    return product_profit_weighted_average()


def sales_by_party_report() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                p.id AS party_id,
                p.code AS party_code,
                p.name AS party_name,
                p.party_type,
                COUNT(ih.id) AS invoice_count,
                COALESCE(SUM(ih.total_net), 0) AS sales_total
            FROM parties p
            LEFT JOIN invoice_headers ih ON ih.party_id = p.id AND ih.invoice_type = 'sales' AND ih.status <> 'cancelled'
            GROUP BY p.id
            ORDER BY sales_total DESC, p.code
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def export_party_balances_csv() -> Path:
    return export_rows_csv("party_balances.csv", party_balances())


def export_party_ledger_csv(party_id: int) -> Path:
    return export_rows_csv(f"party_ledger_{party_id}.csv", party_ledger(party_id))


def export_due_checks_csv() -> Path:
    return export_rows_csv("due_checks.csv", due_checks())


def export_product_profit_csv() -> Path:
    return export_product_profit_weighted_average_csv()


def export_sales_by_party_csv() -> Path:
    return export_rows_csv("sales_by_party.csv", sales_by_party_report())
