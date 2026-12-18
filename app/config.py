from __future__ import annotations
from dataclasses import dataclass, asdict, field
from pathlib import Path
import json
import os

APP_NAME = "Halo AI Accounting"
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("HALO_DATA_DIR", str(BASE_DIR / "data"))).expanduser().resolve()
SETTINGS_PATH = DATA_DIR / "settings.json"
DB_PATH = DATA_DIR / "accounting.db"

@dataclass
class AppSettings:
    company_name: str = "Demo Company"
    fiscal_year: str = "1405"
    database_backend: str = "sqlite"
    sqlite_path: str = str(DB_PATH)
    local_ai_enabled: bool = True
    local_ai_base_url: str = "http://127.0.0.1:8080/v1/chat/completions"
    local_ai_model: str = "local-accounting-model"
    local_ai_timeout_seconds: int = 60
    quick_pinned_pages: list[str] = field(default_factory=lambda: ["pos", "sales_invoice", "cashbank_ops", "stock_alerts", "party_balances"])

def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

def load_settings() -> AppSettings:
    ensure_data_dir()
    if not SETTINGS_PATH.exists():
        settings = AppSettings()
        save_settings(settings)
        return settings
    try:
        raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        return AppSettings(**{**asdict(AppSettings()), **raw})
    except Exception:
        settings = AppSettings()
        save_settings(settings)
        return settings

def save_settings(settings: AppSettings) -> None:
    ensure_data_dir()
    SETTINGS_PATH.write_text(json.dumps(asdict(settings), ensure_ascii=False, indent=2), encoding="utf-8")
