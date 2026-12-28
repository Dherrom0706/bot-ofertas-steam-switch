"""Demo del primer corte con datos de ejemplo."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from deals_bot import format_deal, parse_deals  # noqa: E402


def main() -> None:
    sample_path = ROOT / "data" / "sample_deals.json"
    payload = json.loads(sample_path.read_text(encoding="utf-8"))
    deals = parse_deals(payload)

    print("Datos de ejemplo (no son precios reales):")
    for deal in deals:
        print(f"- {format_deal(deal)}")


if __name__ == "__main__":
    main()
