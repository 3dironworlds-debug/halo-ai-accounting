from __future__ import annotations

import csv
from pathlib import Path
from collections import defaultdict

from app.config import DATA_DIR
from app.db import connect


def _exports_dir() -> Path:
    out = DATA_DIR / "exports"
    out.mkdir(parents=True, exist_ok=True)
    return out


def export_rows_csv(filename: str, rows: list[dict]) -> Path:
    path = _exports_dir() / filename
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


def _inventory_movements() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                m.id,
                m.movement_date,
                m.warehouse_id,
                w.code AS warehouse_code,
                w.title AS warehouse_title,
                m.product_id,
                p.code AS product_code,
                p.title AS product_title,
                p.unit,
                p.item_type,
                m.source_type,
                m.source_id,
                m.quantity_in,
                m.quantity_out,
                m.unit_cost,
                m.description
            FROM inventory_movements m
            JOIN products p ON p.id = m.product_id
            JOIN warehouses w ON w.id = m.warehouse_id
            WHERE p.stock_tracking = 1
            ORDER BY m.product_id, m.movement_date, m.id
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def _product_sale_lines() -> list[dict]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT
                il.id AS line_id,
                ih.id AS invoice_id,
                ih.invoice_no,
                ih.invoice_date,
                ih.status,
                il.product_id,
                p.code AS product_code,
                p.title AS product_title,
                p.unit,
                il.quantity,
                il.net_amount,
                il.unit_price,
                il.discount
            FROM invoice_lines il
            JOIN invoice_headers ih ON ih.id = il.header_id
            JOIN products p ON p.id = il.product_id
            WHERE ih.invoice_type = 'sales'
              AND ih.status <> 'cancelled'
            ORDER BY p.id, ih.invoice_date, ih.id, il.line_no
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def weighted_average_inventory_value() -> list[dict]:
    movements = _inventory_movements()
    grouped: dict[int, list[dict]] = defaultdict(list)
    for movement in movements:
        grouped[int(movement["product_id"])].append(movement)

    rows: list[dict] = []

    for product_id, product_movements in grouped.items():
        first = product_movements[0]
        qty_balance = 0.0
        value_balance = 0.0
        qty_in_total = 0.0
        qty_out_total = 0.0

        for movement in product_movements:
            qty_in = float(movement["quantity_in"] or 0)
            qty_out = float(movement["quantity_out"] or 0)
            unit_cost = float(movement["unit_cost"] or 0)

            if qty_in > 0:
                qty_balance += qty_in
                value_balance += qty_in * unit_cost
                qty_in_total += qty_in

            if qty_out > 0:
                current_average = value_balance / qty_balance if qty_balance > 0 else unit_cost
                qty_balance -= qty_out
                value_balance -= qty_out * current_average
                qty_out_total += qty_out

                if qty_balance < 0:
                    # In this stage we do not block negative inventory. We keep value from going strange.
                    value_balance = 0.0

        avg_cost = value_balance / qty_balance if qty_balance > 0 else 0.0

        rows.append({
            "product_id": product_id,
            "product_code": first["product_code"],
            "product_title": first["product_title"],
            "unit": first["unit"],
            "item_type": first["item_type"],
            "quantity_in": round(qty_in_total, 4),
            "quantity_out": round(qty_out_total, 4),
            "quantity_balance": round(qty_balance, 4),
            "average_cost": round(avg_cost, 4),
            "inventory_value": round(value_balance, 4),
        })

    rows.sort(key=lambda r: (r["product_code"], r["product_title"]))
    return rows


def product_profit_weighted_average() -> list[dict]:
    inventory_values = {int(row["product_id"]): row for row in weighted_average_inventory_value()}

    sale_lines = _product_sale_lines()
    grouped: dict[int, dict] = {}

    for line in sale_lines:
        product_id = int(line["product_id"])
        inv = inventory_values.get(product_id, {})
        avg_cost = float(inv.get("average_cost") or 0)

        if product_id not in grouped:
            grouped[product_id] = {
                "product_id": product_id,
                "product_code": line["product_code"],
                "product_title": line["product_title"],
                "unit": line["unit"],
                "sold_quantity": 0.0,
                "sales_amount": 0.0,
                "estimated_cost": 0.0,
                "estimated_profit": 0.0,
                "profit_margin_percent": 0.0,
                "average_cost": avg_cost,
            }

        qty = float(line["quantity"] or 0)
        sales = float(line["net_amount"] or 0)
        cost = qty * avg_cost

        grouped[product_id]["sold_quantity"] += qty
        grouped[product_id]["sales_amount"] += sales
        grouped[product_id]["estimated_cost"] += cost
        grouped[product_id]["estimated_profit"] += sales - cost

    rows = []
    for row in grouped.values():
        sales_amount = float(row["sales_amount"] or 0)
        profit = float(row["estimated_profit"] or 0)
        row["profit_margin_percent"] = (profit / sales_amount * 100.0) if sales_amount else 0.0
        for key in ["sold_quantity", "sales_amount", "estimated_cost", "estimated_profit", "profit_margin_percent", "average_cost"]:
            row[key] = round(float(row[key] or 0), 4)
        rows.append(row)

    rows.sort(key=lambda r: (r["estimated_profit"], r["sales_amount"]), reverse=True)
    return rows


def export_inventory_value_csv() -> Path:
    return export_rows_csv("inventory_value_weighted_average.csv", weighted_average_inventory_value())


def export_product_profit_weighted_average_csv() -> Path:
    return export_rows_csv("product_profit_weighted_average.csv", product_profit_weighted_average())
