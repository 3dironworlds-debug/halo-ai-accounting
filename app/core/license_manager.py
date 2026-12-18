from __future__ import annotations

import hashlib
import json
import os
import platform
import socket
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.config import DATA_DIR
from app.i18n import tr

LICENSE_PATH = DATA_DIR / "license.json"
TRIAL_DAYS = 30

# Prototype secret. For a real commercial release, move license signing to a private server/tool.
LICENSE_SECRET = "HALO_AI_ACCOUNTING_STAGE15_PRIVATE_LICENSE_SECRET_CHANGE_ME"


@dataclass
class LicenseInfo:
    edition: str
    customer_name: str
    fingerprint: str
    issued_at: str
    expires_at: str
    activation_code: str
    status: str = "trial"


EDITION_FEATURES = {
    "trial": {
        "title": "نسخه آزمایشی",
        "features": ["accounting", "sales", "purchase", "inventory", "cashbank", "checks", "reports"],
        "max_days": 30,
        "commercial": False,
    },
    "store": {
        "title": "نسخه فروشگاهی",
        "features": ["accounting", "sales", "purchase", "inventory", "cashbank", "checks", "reports", "barcode_pos_ready"],
        "max_days": 365,
        "commercial": True,
    },
    "company": {
        "title": "نسخه شرکتی",
        "features": ["accounting", "sales", "purchase", "inventory", "cashbank", "checks", "reports", "audit", "users"],
        "max_days": 365,
        "commercial": True,
    },
    "production": {
        "title": "نسخه تولیدی",
        "features": ["accounting", "sales", "purchase", "inventory", "cashbank", "checks", "reports", "production_ready"],
        "max_days": 365,
        "commercial": True,
    },
    "enterprise": {
        "title": "نسخه سازمانی",
        "features": ["all"],
        "max_days": 365,
        "commercial": True,
    },
}


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso(dt: datetime) -> str:
    return dt.replace(microsecond=0).isoformat() + "Z"


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", ""))


def get_machine_fingerprint() -> str:
    raw = "|".join([
        platform.system(),
        platform.release(),
        platform.machine(),
        socket.gethostname(),
        str(uuid.getnode()),
        os.getenv("USERNAME") or os.getenv("USER") or "",
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32].upper()


def make_activation_code(fingerprint: str, edition: str, expires_at: str, customer_name: str) -> str:
    payload = f"{fingerprint}|{edition}|{expires_at}|{customer_name}|{LICENSE_SECRET}"
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest().upper()
    return "-".join([digest[i:i+5] for i in range(0, 25, 5)])


def make_request_code() -> str:
    fingerprint = get_machine_fingerprint()
    digest = hashlib.sha256((fingerprint + "|REQUEST").encode("utf-8")).hexdigest().upper()
    return "-".join([digest[i:i+4] for i in range(0, 24, 4)])


def create_trial_license() -> LicenseInfo:
    ensure_data_dir()
    fingerprint = get_machine_fingerprint()
    issued = now_utc()
    expires = issued + timedelta(days=TRIAL_DAYS)
    expires_text = iso(expires)
    info = LicenseInfo(
        edition="trial",
        customer_name="Trial User",
        fingerprint=fingerprint,
        issued_at=iso(issued),
        expires_at=expires_text,
        activation_code=make_activation_code(fingerprint, "trial", expires_text, "Trial User"),
        status="trial",
    )
    save_license(info)
    return info


def save_license(info: LicenseInfo) -> None:
    ensure_data_dir()
    LICENSE_PATH.write_text(json.dumps(asdict(info), ensure_ascii=False, indent=2), encoding="utf-8")


def load_license() -> LicenseInfo:
    ensure_data_dir()
    if not LICENSE_PATH.exists():
        return create_trial_license()

    try:
        data = json.loads(LICENSE_PATH.read_text(encoding="utf-8"))
        return LicenseInfo(**data)
    except Exception:
        return create_trial_license()


def verify_license(info: LicenseInfo | None = None) -> tuple[bool, str]:
    info = info or load_license()

    current_fingerprint = get_machine_fingerprint()
    if info.fingerprint != current_fingerprint:
        return False, "این لایسنس برای این سیستم صادر نشده است."

    expected_code = make_activation_code(
        info.fingerprint,
        info.edition,
        info.expires_at,
        info.customer_name,
    )
    if expected_code != info.activation_code:
        return False, "کد فعال‌سازی معتبر نیست یا فایل لایسنس دستکاری شده است."

    try:
        expires = parse_iso(info.expires_at)
    except Exception:
        return False, "تاریخ انقضای لایسنس معتبر نیست."

    if now_utc() > expires:
        return False, "لایسنس یا دوره آزمایشی منقضی شده است."

    return True, "لایسنس معتبر است."


def license_days_left(info: LicenseInfo | None = None) -> int:
    info = info or load_license()
    try:
        return max(0, (parse_iso(info.expires_at) - now_utc()).days)
    except Exception:
        return 0


def apply_license(edition: str, customer_name: str, expires_at: str, activation_code: str) -> LicenseInfo:
    if edition not in EDITION_FEATURES:
        raise ValueError("نسخه انتخاب‌شده معتبر نیست.")

    fingerprint = get_machine_fingerprint()
    info = LicenseInfo(
        edition=edition,
        customer_name=customer_name.strip() or "Customer",
        fingerprint=fingerprint,
        issued_at=iso(now_utc()),
        expires_at=expires_at.strip(),
        activation_code=activation_code.strip().upper(),
        status="active",
    )

    ok, message = verify_license(info)
    if not ok:
        raise ValueError(message)

    save_license(info)
    return info


def license_summary() -> dict:
    info = load_license()
    ok, message = verify_license(info)
    edition_info = EDITION_FEATURES.get(info.edition, {})
    return {
        "ok": ok,
        "message": tr(message),
        "edition": info.edition,
        "edition_title": tr(edition_info.get("title", info.edition)),
        "customer_name": info.customer_name,
        "fingerprint": info.fingerprint,
        "request_code": make_request_code(),
        "issued_at": info.issued_at,
        "expires_at": info.expires_at,
        "days_left": license_days_left(info),
        "status": info.status,
        "features": edition_info.get("features", []),
        "license_path": str(LICENSE_PATH),
    }


def generate_license_for_tool(fingerprint: str, edition: str, days: int, customer_name: str) -> dict:
    if edition not in EDITION_FEATURES:
        raise ValueError("Invalid edition")
    issued = now_utc()
    expires_at = iso(issued + timedelta(days=int(days)))
    code = make_activation_code(fingerprint.strip().upper(), edition, expires_at, customer_name.strip())
    return {
        "edition": edition,
        "customer_name": customer_name.strip(),
        "fingerprint": fingerprint.strip().upper(),
        "issued_at": iso(issued),
        "expires_at": expires_at,
        "activation_code": code,
    }
