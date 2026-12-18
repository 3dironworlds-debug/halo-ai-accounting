from __future__ import annotations
from decimal import Decimal, ROUND_HALF_UP

def to_money(value: float | int | str | Decimal) -> Decimal:
    text = str(value).strip().replace(",", "")
    if not text:
        text = "0"
    return Decimal(text).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def format_money(value: float | int | str | Decimal) -> str:
    return f"{to_money(value):,.2f}"

def parse_float(value: str | float | int | None) -> float:
    if value is None:
        return 0.0
    text = str(value).strip().replace(",", "")
    if not text:
        return 0.0
    return float(text)
