from __future__ import annotations

from app.db import connect
from app.core.security import require_permission
from app.core.audit import log_action


def list_products(active_only: bool = False) -> list[dict]:
    conn = connect()
    try:
        q = """
        SELECT
            id, code, title, item_type, unit, sale_price, purchase_price,
            COALESCE(barcode, '') AS barcode,
            COALESCE(storage_location, '') AS storage_location,
            COALESCE(min_stock, 0) AS min_stock,
            COALESCE(reorder_point, 0) AS reorder_point,
            stock_tracking, is_active, created_at
        FROM products
        """
        if active_only:
            q += " WHERE is_active = 1"
        q += " ORDER BY code"
        return [dict(r) for r in conn.execute(q).fetchall()]
    finally:
        conn.close()


def create_product(
    code: str,
    title: str,
    item_type: str,
    unit: str,
    sale_price: float,
    purchase_price: float,
    stock_tracking: bool,
    barcode: str = "",
    storage_location: str = "",
    min_stock: float = 0,
    reorder_point: float = 0,
) -> int:
    require_permission("manage_master_data")
    if item_type not in {"goods", "service"}:
        raise ValueError("نوع کالا/خدمت معتبر نیست.")
    if not code.strip() or not title.strip():
        raise ValueError("کد و عنوان کالا/خدمت الزامی است.")
    if item_type == "service":
        stock_tracking = False
        min_stock = 0
        reorder_point = 0

    conn = connect()
    try:
        cur = conn.execute(
            """
            INSERT INTO products(
                code, title, item_type, unit, sale_price, purchase_price,
                barcode, storage_location, min_stock, reorder_point, stock_tracking
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code.strip(),
                title.strip(),
                item_type,
                unit.strip() or "عدد",
                float(sale_price or 0),
                float(purchase_price or 0),
                barcode.strip(),
                storage_location.strip(),
                float(min_stock or 0),
                float(reorder_point or 0),
                1 if stock_tracking else 0,
            ),
        )
        conn.commit()
        product_id = int(cur.lastrowid)
        log_action("create", "product", product_id, {"code": code.strip(), "title": title.strip(), "item_type": item_type})
        return product_id
    finally:
        conn.close()


def update_product(
    product_id: int,
    code: str,
    title: str,
    item_type: str,
    unit: str,
    sale_price: float,
    purchase_price: float,
    stock_tracking: bool,
    is_active: bool = True,
    barcode: str = "",
    storage_location: str = "",
    min_stock: float = 0,
    reorder_point: float = 0,
) -> None:
    require_permission("manage_master_data")
    if item_type not in {"goods", "service"}:
        raise ValueError("نوع کالا/خدمت معتبر نیست.")
    if not code.strip() or not title.strip():
        raise ValueError("کد و عنوان کالا/خدمت الزامی است.")
    if item_type == "service":
        stock_tracking = False
        min_stock = 0
        reorder_point = 0

    conn = connect()
    try:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (int(product_id),)).fetchone()
        if row is None:
            raise ValueError("کالا/خدمت پیدا نشد.")

        conn.execute(
            """
            UPDATE products
            SET code = ?, title = ?, item_type = ?, unit = ?, sale_price = ?,
                purchase_price = ?, barcode = ?, storage_location = ?,
                min_stock = ?, reorder_point = ?, stock_tracking = ?, is_active = ?
            WHERE id = ?
            """,
            (
                code.strip(),
                title.strip(),
                item_type,
                unit.strip() or "عدد",
                float(sale_price or 0),
                float(purchase_price or 0),
                barcode.strip(),
                storage_location.strip(),
                float(min_stock or 0),
                float(reorder_point or 0),
                1 if stock_tracking else 0,
                1 if is_active else 0,
                int(product_id),
            ),
        )
        conn.commit()
        log_action("update", "product", int(product_id), {"code": code.strip(), "title": title.strip()})
    finally:
        conn.close()


def deactivate_product(product_id: int) -> None:
    require_permission("manage_master_data")
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (int(product_id),)).fetchone()
        if row is None:
            raise ValueError("کالا/خدمت پیدا نشد.")

        conn.execute("UPDATE products SET is_active = 0 WHERE id = ?", (int(product_id),))
        conn.commit()
        log_action("deactivate", "product", int(product_id), {"code": row["code"], "title": row["title"]})
    finally:
        conn.close()
