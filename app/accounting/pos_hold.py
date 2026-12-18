from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from app.config import DATA_DIR

HOLD_DIR = DATA_DIR / "pos_holds"


def ensure_hold_dir() -> Path:
    HOLD_DIR.mkdir(parents=True, exist_ok=True)
    return HOLD_DIR


def _safe_filename(value: str) -> str:
    cleaned = "".join(ch for ch in value if ch.isalnum() or ch in ("-", "_"))
    return cleaned or uuid4().hex


def save_held_sale(payload: dict, title: str = "") -> Path:
    ensure_hold_dir()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    hold_id = f"hold_{stamp}_{uuid4().hex[:8]}"
    payload = dict(payload)
    payload["hold_id"] = hold_id
    payload["title"] = title.strip() or f"فروش نگه‌داشته‌شده {stamp}"
    payload["created_at"] = datetime.now().isoformat(timespec="seconds")
    path = HOLD_DIR / f"{_safe_filename(hold_id)}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def list_held_sales() -> list[dict]:
    ensure_hold_dir()
    rows: list[dict] = []
    for path in sorted(HOLD_DIR.glob("*.json"), reverse=True):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            data["_path"] = str(path)
            rows.append(data)
        except Exception:
            continue
    return rows


def load_held_sale(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise ValueError("فایل فروش نگه‌داشته‌شده پیدا نشد.")
    return json.loads(p.read_text(encoding="utf-8"))


def delete_held_sale(path: str) -> None:
    p = Path(path)
    if p.exists():
        p.unlink()
