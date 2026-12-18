from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.license_manager import generate_license_for_tool


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate offline license for Halo AI Accounting.")
    parser.add_argument("--fingerprint", required=True)
    parser.add_argument("--edition", default="company", choices=["trial", "store", "company", "production", "enterprise"])
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--customer", required=True)
    args = parser.parse_args()

    data = generate_license_for_tool(args.fingerprint, args.edition, args.days, args.customer)
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
