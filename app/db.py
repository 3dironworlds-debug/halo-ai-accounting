from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Iterable, Any
from app.config import DB_PATH, ensure_data_dir

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    national_id TEXT,
    economic_code TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    locked_at TEXT,
    locked_by_user_id INTEGER
);

CREATE TABLE IF NOT EXISTS fiscal_years (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    start_date TEXT,
    end_date TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY(company_id) REFERENCES companies(id)
);

CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    account_type TEXT NOT NULL,
    level INTEGER NOT NULL DEFAULT 1,
    parent_id INTEGER,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(parent_id) REFERENCES accounts(id)
);

CREATE TABLE IF NOT EXISTS parties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    party_type TEXT NOT NULL DEFAULT 'customer',
    phone TEXT,
    mobile TEXT,
    address TEXT,
    national_id TEXT,
    economic_code TEXT,
    credit_limit REAL NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    item_type TEXT NOT NULL DEFAULT 'goods',
    unit TEXT NOT NULL DEFAULT 'عدد',
    sale_price REAL NOT NULL DEFAULT 0,
    purchase_price REAL NOT NULL DEFAULT 0,
    barcode TEXT,
    storage_location TEXT,
    min_stock REAL NOT NULL DEFAULT 0,
    reorder_point REAL NOT NULL DEFAULT 0,
    stock_tracking INTEGER NOT NULL DEFAULT 1,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS warehouses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS journal_headers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_no INTEGER NOT NULL UNIQUE,
    doc_date TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'draft',
    source_type TEXT,
    source_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS journal_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    header_id INTEGER NOT NULL,
    line_no INTEGER NOT NULL,
    account_id INTEGER NOT NULL,
    description TEXT,
    debit REAL NOT NULL DEFAULT 0,
    credit REAL NOT NULL DEFAULT 0,
    party_id INTEGER,
    FOREIGN KEY(header_id) REFERENCES journal_headers(id) ON DELETE CASCADE,
    FOREIGN KEY(account_id) REFERENCES accounts(id),
    FOREIGN KEY(party_id) REFERENCES parties(id)
);

CREATE TABLE IF NOT EXISTS invoice_headers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_no INTEGER NOT NULL,
    invoice_type TEXT NOT NULL,
    invoice_date TEXT NOT NULL,
    party_id INTEGER NOT NULL,
    warehouse_id INTEGER,
    description TEXT,
    total_gross REAL NOT NULL DEFAULT 0,
    total_discount REAL NOT NULL DEFAULT 0,
    total_net REAL NOT NULL DEFAULT 0,
    journal_header_id INTEGER,
    status TEXT NOT NULL DEFAULT 'posted',
    cancelled_at TEXT,
    cancel_reason TEXT,
    reversal_journal_header_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(invoice_no, invoice_type),
    FOREIGN KEY(party_id) REFERENCES parties(id),
    FOREIGN KEY(warehouse_id) REFERENCES warehouses(id),
    FOREIGN KEY(journal_header_id) REFERENCES journal_headers(id)
);

CREATE TABLE IF NOT EXISTS invoice_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    header_id INTEGER NOT NULL,
    line_no INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    description TEXT,
    quantity REAL NOT NULL DEFAULT 0,
    unit_price REAL NOT NULL DEFAULT 0,
    discount REAL NOT NULL DEFAULT 0,
    gross_amount REAL NOT NULL DEFAULT 0,
    net_amount REAL NOT NULL DEFAULT 0,
    FOREIGN KEY(header_id) REFERENCES invoice_headers(id) ON DELETE CASCADE,
    FOREIGN KEY(product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS inventory_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movement_date TEXT NOT NULL,
    warehouse_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    source_type TEXT,
    source_id INTEGER,
    quantity_in REAL NOT NULL DEFAULT 0,
    quantity_out REAL NOT NULL DEFAULT 0,
    unit_cost REAL NOT NULL DEFAULT 0,
    description TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(warehouse_id) REFERENCES warehouses(id),
    FOREIGN KEY(product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS cash_bank_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'cash',
    account_code TEXT NOT NULL,
    bank_name TEXT,
    account_no TEXT,
    card_no TEXT,
    iban TEXT,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS receipts_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rp_no INTEGER NOT NULL UNIQUE,
    rp_type TEXT NOT NULL,
    rp_date TEXT NOT NULL,
    party_id INTEGER,
    cash_bank_id INTEGER NOT NULL,
    expense_account_code TEXT,
    amount REAL NOT NULL DEFAULT 0,
    description TEXT,
    journal_header_id INTEGER,
    status TEXT NOT NULL DEFAULT 'posted',
    cancelled_at TEXT,
    cancel_reason TEXT,
    reversal_journal_header_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(party_id) REFERENCES parties(id),
    FOREIGN KEY(cash_bank_id) REFERENCES cash_bank_accounts(id),
    FOREIGN KEY(journal_header_id) REFERENCES journal_headers(id)
);


CREATE TABLE IF NOT EXISTS check_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    check_no TEXT NOT NULL,
    check_type TEXT NOT NULL,
    issue_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    party_id INTEGER NOT NULL,
    cash_bank_id INTEGER,
    bank_name TEXT,
    branch_name TEXT,
    amount REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending',
    description TEXT,
    settlement_date TEXT,
    journal_header_id INTEGER,
    cancelled_at TEXT,
    cancel_reason TEXT,
    reversal_journal_header_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(party_id) REFERENCES parties(id),
    FOREIGN KEY(cash_bank_id) REFERENCES cash_bank_accounts(id),
    FOREIGN KEY(journal_header_id) REFERENCES journal_headers(id)
);


CREATE TABLE IF NOT EXISTS app_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'viewer',
    password_hash TEXT,
    must_change_password INTEGER NOT NULL DEFAULT 0,
    last_login_at TEXT,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);




CREATE TABLE IF NOT EXISTS return_headers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    return_no INTEGER NOT NULL,
    return_type TEXT NOT NULL,
    return_date TEXT NOT NULL,
    original_invoice_id INTEGER NOT NULL,
    party_id INTEGER NOT NULL,
    warehouse_id INTEGER,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'posted',
    total_gross REAL NOT NULL DEFAULT 0,
    total_discount REAL NOT NULL DEFAULT 0,
    total_net REAL NOT NULL DEFAULT 0,
    journal_header_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(return_no, return_type),
    FOREIGN KEY(original_invoice_id) REFERENCES invoice_headers(id),
    FOREIGN KEY(party_id) REFERENCES parties(id),
    FOREIGN KEY(warehouse_id) REFERENCES warehouses(id),
    FOREIGN KEY(journal_header_id) REFERENCES journal_headers(id)
);

CREATE TABLE IF NOT EXISTS return_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    header_id INTEGER NOT NULL,
    line_no INTEGER NOT NULL,
    original_line_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    description TEXT,
    quantity REAL NOT NULL,
    unit_price REAL NOT NULL,
    discount REAL NOT NULL DEFAULT 0,
    gross_amount REAL NOT NULL,
    net_amount REAL NOT NULL,
    FOREIGN KEY(header_id) REFERENCES return_headers(id),
    FOREIGN KEY(original_line_id) REFERENCES invoice_lines(id),
    FOREIGN KEY(product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS opening_balance_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_type TEXT NOT NULL,
    entry_date TEXT NOT NULL,
    entity_id INTEGER,
    entity_code TEXT,
    entity_title TEXT,
    side TEXT,
    amount REAL NOT NULL DEFAULT 0,
    quantity REAL NOT NULL DEFAULT 0,
    unit_cost REAL NOT NULL DEFAULT 0,
    journal_header_id INTEGER,
    inventory_movement_id INTEGER,
    description TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pos_shifts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shift_no TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL,
    cash_bank_id INTEGER,
    opened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at TEXT,
    opening_cash REAL NOT NULL DEFAULT 0,
    counted_cash REAL,
    expected_cash REAL,
    difference_amount REAL,
    status TEXT NOT NULL DEFAULT 'open',
    open_note TEXT,
    close_note TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES app_users(id),
    FOREIGN KEY(cash_bank_id) REFERENCES cash_bank_accounts(id)
);

CREATE TABLE IF NOT EXISTS audit_trail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_user_id INTEGER,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id INTEGER,
    details TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(actor_user_id) REFERENCES app_users(id)
);

CREATE TABLE IF NOT EXISTS numbering_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL UNIQUE,
    prefix TEXT NOT NULL DEFAULT '',
    next_number INTEGER NOT NULL DEFAULT 1,
    padding INTEGER NOT NULL DEFAULT 5,
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS ai_audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER,
    severity TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    raw_response TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

DEFAULT_ACCOUNTS = [
    ("1000", "دارایی‌ها", "asset", 1, None),
    ("1100", "صندوق و بانک", "asset", 2, "1000"),
    ("1110", "صندوق", "asset", 3, "1100"),
    ("1120", "بانک", "asset", 3, "1100"),
    ("1200", "حساب‌های دریافتنی", "asset", 2, "1000"),
    ("1300", "موجودی کالا", "asset", 2, "1000"),
    ("2000", "بدهی‌ها", "liability", 1, None),
    ("2100", "حساب‌های پرداختنی", "liability", 2, "2000"),
    ("2200", "اسناد پرداختنی", "liability", 2, "2000"),
    ("3000", "حقوق صاحبان سرمایه", "equity", 1, None),
    ("3100", "سرمایه", "equity", 2, "3000"),
    ("4000", "درآمدها", "revenue", 1, None),
    ("4100", "فروش کالا و خدمات", "revenue", 2, "4000"),
    ("5000", "هزینه‌ها", "expense", 1, None),
    ("5100", "هزینه عمومی و اداری", "expense", 2, "5000"),
    ("5200", "هزینه حقوق و دستمزد", "expense", 2, "5000"),
    ("5300", "بهای تمام شده کالای فروش رفته", "expense", 2, "5000"),
]

def connect(db_path: Path | str = DB_PATH) -> sqlite3.Connection:
    ensure_data_dir()
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def initialize_database(db_path: Path | str = DB_PATH) -> None:
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        safe_migrations(conn)
        seed_defaults(conn)
        conn.commit()
    finally:
        conn.close()

def table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
    return row is not None

def column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    if not table_exists(conn, table):
        return False
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(row["name"] == column for row in rows)

def safe_add_column(conn: sqlite3.Connection, table: str, column: str, sql: str) -> None:
    if table_exists(conn, table) and not column_exists(conn, table, column):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {sql}")

def safe_migrations(conn: sqlite3.Connection) -> None:
    safe_add_column(conn, "journal_headers", "source_type", "source_type TEXT")
    safe_add_column(conn, "journal_headers", "source_id", "source_id INTEGER")
    safe_add_column(conn, "parties", "economic_code", "economic_code TEXT")
    safe_add_column(conn, "parties", "credit_limit", "credit_limit REAL NOT NULL DEFAULT 0")
    safe_add_column(conn, "parties", "is_active", "is_active INTEGER NOT NULL DEFAULT 1")

    safe_add_column(conn, "journal_headers", "locked_at", "locked_at TEXT")
    safe_add_column(conn, "journal_headers", "locked_by_user_id", "locked_by_user_id INTEGER")
    safe_add_column(conn, "app_users", "password_hash", "password_hash TEXT")
    safe_add_column(conn, "app_users", "must_change_password", "must_change_password INTEGER NOT NULL DEFAULT 0")
    safe_add_column(conn, "app_users", "last_login_at", "last_login_at TEXT")
    safe_add_column(conn, "invoice_headers", "cancelled_at", "cancelled_at TEXT")
    safe_add_column(conn, "invoice_headers", "cancel_reason", "cancel_reason TEXT")
    safe_add_column(conn, "invoice_headers", "reversal_journal_header_id", "reversal_journal_header_id INTEGER")
    safe_add_column(conn, "receipts_payments", "status", "status TEXT NOT NULL DEFAULT 'posted'")
    safe_add_column(conn, "receipts_payments", "cancelled_at", "cancelled_at TEXT")
    safe_add_column(conn, "receipts_payments", "cancel_reason", "cancel_reason TEXT")
    safe_add_column(conn, "receipts_payments", "reversal_journal_header_id", "reversal_journal_header_id INTEGER")
    safe_add_column(conn, "check_records", "cancelled_at", "cancelled_at TEXT")
    safe_add_column(conn, "check_records", "cancel_reason", "cancel_reason TEXT")
    safe_add_column(conn, "check_records", "reversal_journal_header_id", "reversal_journal_header_id INTEGER")
    safe_add_column(conn, "products", "barcode", "barcode TEXT")
    safe_add_column(conn, "products", "storage_location", "storage_location TEXT")
    safe_add_column(conn, "products", "min_stock", "min_stock REAL NOT NULL DEFAULT 0")
    safe_add_column(conn, "products", "reorder_point", "reorder_point REAL NOT NULL DEFAULT 0")

def seed_defaults(conn: sqlite3.Connection) -> None:
    if conn.execute("SELECT COUNT(*) AS c FROM companies").fetchone()["c"] == 0:
        conn.execute("INSERT INTO companies(name) VALUES (?)", ("Demo Company",))
        conn.execute("INSERT INTO fiscal_years(company_id, title, start_date, end_date, is_active) VALUES (1, ?, ?, ?, 1)",
                     ("1405", "1405/01/01", "1405/12/29"))

    if conn.execute("SELECT COUNT(*) AS c FROM accounts").fetchone()["c"] == 0:
        code_to_id = {}
        for code, title, acc_type, level, parent_code in DEFAULT_ACCOUNTS:
            parent_id = code_to_id.get(parent_code) if parent_code else None
            cur = conn.execute(
                "INSERT INTO accounts(code, title, account_type, level, parent_id) VALUES (?, ?, ?, ?, ?)",
                (code, title, acc_type, level, parent_id)
            )
            code_to_id[code] = int(cur.lastrowid)

    if conn.execute("SELECT COUNT(*) AS c FROM warehouses").fetchone()["c"] == 0:
        conn.execute("INSERT INTO warehouses(code, title) VALUES (?, ?)", ("MAIN", "انبار اصلی"))

    if conn.execute("SELECT COUNT(*) AS c FROM parties").fetchone()["c"] == 0:
        conn.execute("INSERT INTO parties(code, name, party_type, mobile, address) VALUES (?, ?, ?, ?, ?)",
                     ("CUST-001", "مشتری نمونه", "customer", "09120000000", "آدرس نمونه"))
        conn.execute("INSERT INTO parties(code, name, party_type, mobile, address) VALUES (?, ?, ?, ?, ?)",
                     ("VEND-001", "فروشنده نمونه", "vendor", "09121111111", "آدرس فروشنده"))

    if conn.execute("SELECT COUNT(*) AS c FROM products").fetchone()["c"] == 0:
        conn.execute("""INSERT INTO products(code, title, item_type, unit, sale_price, purchase_price, stock_tracking)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                     ("P-001", "کالای نمونه", "goods", "عدد", 250000, 150000, 1))
        conn.execute("""INSERT INTO products(code, title, item_type, unit, sale_price, purchase_price, stock_tracking)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                     ("S-001", "خدمت نمونه", "service", "ساعت", 500000, 0, 0))

    if conn.execute("SELECT COUNT(*) AS c FROM cash_bank_accounts").fetchone()["c"] == 0:
        conn.execute("""INSERT INTO cash_bank_accounts(code, title, kind, account_code, bank_name)
                        VALUES (?, ?, ?, ?, ?)""", ("CASH-001", "صندوق اصلی", "cash", "1110", ""))
        conn.execute("""INSERT INTO cash_bank_accounts(code, title, kind, account_code, bank_name)
                        VALUES (?, ?, ?, ?, ?)""", ("BANK-001", "بانک اصلی", "bank", "1120", "بانک نمونه"))


    if conn.execute("SELECT COUNT(*) AS c FROM app_users").fetchone()["c"] == 0:
        conn.execute("""
            INSERT INTO app_users(username, display_name, role, is_active)
            VALUES (?, ?, ?, 1)
        """, ("admin", "مدیر سیستم", "admin"))
        conn.execute("""
            INSERT INTO app_users(username, display_name, role, is_active)
            VALUES (?, ?, ?, 1)
        """, ("accountant", "حسابدار", "accountant"))
        conn.execute("""
            INSERT INTO app_users(username, display_name, role, is_active)
            VALUES (?, ?, ?, 1)
        """, ("cashier", "صندوقدار", "cashier"))

    if conn.execute("SELECT COUNT(*) AS c FROM numbering_settings").fetchone()["c"] == 0:
        defaults = [
            ("journal", "J-", 1, 6),
            ("sales_invoice", "SI-", 1, 6),
            ("purchase_invoice", "PI-", 1, 6),
            ("receipt_payment", "RP-", 1, 6),
            ("check", "CH-", 1, 6),
        ]
        for entity_type, prefix, next_number, padding in defaults:
            conn.execute("""
                INSERT INTO numbering_settings(entity_type, prefix, next_number, padding)
                VALUES (?, ?, ?, ?)
            """, (entity_type, prefix, next_number, padding))

def fetch_all(query: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
    conn = connect()
    try:
        return list(conn.execute(query, tuple(params)).fetchall())
    finally:
        conn.close()
