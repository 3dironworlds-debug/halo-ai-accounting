from __future__ import annotations
from app.db import connect

def list_warehouses(active_only: bool = False) -> list[dict]:
    conn = connect()
    try:
        q = "SELECT * FROM warehouses"
        if active_only:
            q += " WHERE is_active = 1"
        q += " ORDER BY code"
        return [dict(r) for r in conn.execute(q).fetchall()]
    finally:
        conn.close()

def inventory_balance() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute("""
            SELECT w.code AS warehouse_code, w.title AS warehouse_title,
                   p.code AS product_code, p.title AS product_title, p.unit,
                   COALESCE(SUM(m.quantity_in), 0) AS quantity_in,
                   COALESCE(SUM(m.quantity_out), 0) AS quantity_out,
                   COALESCE(SUM(m.quantity_in), 0) - COALESCE(SUM(m.quantity_out), 0) AS balance
            FROM products p
            CROSS JOIN warehouses w
            LEFT JOIN inventory_movements m ON m.product_id = p.id AND m.warehouse_id = w.id
            WHERE p.stock_tracking = 1
            GROUP BY w.id, p.id
            ORDER BY w.code, p.code
        """).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def add_manual_stock(movement_date: str, warehouse_id: int, product_id: int, quantity: float, unit_cost: float, description: str) -> int:
    if quantity <= 0:
        raise ValueError("تعداد ورود به انبار باید مثبت باشد.")
    conn = connect()
    try:
        cur = conn.execute("""
            INSERT INTO inventory_movements(movement_date, warehouse_id, product_id, source_type, source_id,
                                            quantity_in, quantity_out, unit_cost, description)
            VALUES (?, ?, ?, 'manual_in', NULL, ?, 0, ?, ?)
        """, (movement_date.strip(), int(warehouse_id), int(product_id), float(quantity), float(unit_cost or 0), description.strip()))
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()
