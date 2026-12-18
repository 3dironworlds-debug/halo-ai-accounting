from __future__ import annotations

import csv
from pathlib import Path
from collections import defaultdict

from app.config import DATA_DIR
from app.db import connect


ALLOW_NEGATIVE_STOCK = False


def exports_dir() -> Path:
    out = DATA_DIR / "exports"
    out.mkdir(parents=True, exist_ok=True)
    return out


def current_stock_balance(warehouse_id: int, product_id: int) -> float:
    conn = connect()
    try:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(quantity_in), 0) - COALESCE(SUM(quantity_out), 0) AS balance
            FROM inventory_movements
            WHERE warehouse_id = ? AND product_id = ?
            """,
            (int(warehouse_id), int(product_id)),
        ).fetchone()
        return float(row["balance"] or 0)
    finally:
        conn.close()


def current_stock_map(warehouse_id: int) -> dict[int, float]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT product_id, COALESCE(SUM(quantity_in), 0) - COALESCE(SUM(quantity_out), 0) AS balance
            FROM inventory_movements
            WHERE warehouse_id = ?
            GROUP BY product_id
            """,
            (int(warehouse_id),),
        ).fetchall()
        return {int(r["product_id"]): float(r["balance"] or 0) for r in rows}
    finally:
        conn.close()


def validate_sales_stock_availability(warehouse_id: int | None, lines: list) -> list[str]:
    if ALLOW_NEGATIVE_STOCK:
        return []

    if not warehouse_id:
        return ["برای کنترل موجودی فروش، انبار باید انتخاب شود."]

    required: dict[int, float] = defaultdict(float)
    conn = connect()
    try:
        for line in lines:
            product = conn.execute("SELECT * FROM products WHERE id = ?", (int(line.product_id),)).fetchone()
            if product is None:
                continue
            if int(product["stock_tracking"] or 0):
                required[int(line.product_id)] += float(line.quantity or 0)

        if not required:
            return []

        balances = current_stock_map(int(warehouse_id))
        errors: list[str] = []

        for product_id, needed_qty in required.items():
            product = conn.execute("SELECT code, title, unit FROM products WHERE id = ?", (product_id,)).fetchone()
            balance = float(balances.get(product_id, 0))
            if needed_qty > balance:
                errors.append(
                    f"موجودی کافی نیست: {product['code']} - {product['title']} | "
                    f"موجودی: {balance:g} {product['unit']} | تعداد فروش: {needed_qty:g} {product['unit']}"
                )

        return errors
    finally:
        conn.close()


def low_stock_report() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                w.id AS warehouse_id,
                w.code AS warehouse_code,
                w.title AS warehouse_title,
                p.id AS product_id,
                p.code AS product_code,
                p.title AS product_title,
                p.unit,
                p.barcode,
                p.storage_location,
                p.min_stock,
                p.reorder_point,
                COALESCE(SUM(m.quantity_in), 0) AS quantity_in,
                COALESCE(SUM(m.quantity_out), 0) AS quantity_out,
                COALESCE(SUM(m.quantity_in), 0) - COALESCE(SUM(m.quantity_out), 0) AS balance
            FROM products p
            CROSS JOIN warehouses w
            LEFT JOIN inventory_movements m ON m.product_id = p.id AND m.warehouse_id = w.id
            WHERE p.is_active = 1
              AND p.stock_tracking = 1
            GROUP BY w.id, p.id
            ORDER BY w.code, p.code
            """
        ).fetchall()

        result = []
        for row in rows:
            d = dict(row)
            balance = float(d["balance"] or 0)
            min_stock = float(d["min_stock"] or 0)
            reorder_point = float(d["reorder_point"] or 0)

            status = "normal"
            shortage = 0.0
            suggested_order = 0.0

            if min_stock > 0 and balance < min_stock:
                status = "below_minimum"
                shortage = min_stock - balance
                suggested_order = max(shortage, reorder_point - balance if reorder_point > 0 else shortage)
            elif reorder_point > 0 and balance <= reorder_point:
                status = "reorder"
                suggested_order = reorder_point - balance

            d["status"] = status
            d["shortage"] = round(shortage, 4)
            d["suggested_order"] = round(max(0.0, suggested_order), 4)

            if status != "normal":
                result.append(d)

        return result
    finally:
        conn.close()


def full_stock_policy_report() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                w.id AS warehouse_id,
                w.code AS warehouse_code,
                w.title AS warehouse_title,
                p.id AS product_id,
                p.code AS product_code,
                p.title AS product_title,
                p.unit,
                p.barcode,
                p.storage_location,
                p.min_stock,
                p.reorder_point,
                COALESCE(SUM(m.quantity_in), 0) AS quantity_in,
                COALESCE(SUM(m.quantity_out), 0) AS quantity_out,
                COALESCE(SUM(m.quantity_in), 0) - COALESCE(SUM(m.quantity_out), 0) AS balance
            FROM products p
            CROSS JOIN warehouses w
            LEFT JOIN inventory_movements m ON m.product_id = p.id AND m.warehouse_id = w.id
            WHERE p.is_active = 1
              AND p.stock_tracking = 1
            GROUP BY w.id, p.id
            ORDER BY w.code, p.code
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def export_low_stock_csv() -> Path:
    rows = low_stock_report()
    path = exports_dir() / "low_stock_alerts.csv"
    fieldnames = [
        "warehouse_code", "warehouse_title", "product_code", "product_title",
        "unit", "barcode", "storage_location", "min_stock", "reorder_point",
        "balance", "status", "shortage", "suggested_order"
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    return path
