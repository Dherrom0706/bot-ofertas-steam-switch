"""Demo con datos de ejemplo: guardar en SQLite y filtrar por géneros."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from deals_bot import format_deal, parse_deals  # noqa: E402
from deals_bot.storage import (  # noqa: E402
    PREFERRED_GENRES,
    connect,
    init_db,
    list_deals,
    save_deals,
)


def main() -> None:
    payload = json.loads(
        (ROOT / "data" / "sample_deals.json").read_text(encoding="utf-8")
    )
    genres_by_slug = json.loads(
        (ROOT / "data" / "sample_genres.json").read_text(encoding="utf-8")
    )
    deals = parse_deals(payload)

    conn = connect(ROOT / "data" / "deals.db")
    try:
        init_db(conn)
        save_deals(conn, deals, genres_by_slug)
        stored = list_deals(conn, genres=set(PREFERRED_GENRES))
    finally:
        conn.close()

    print("Datos de ejemplo (no son precios reales), guardados en SQLite")
    print("y filtrados por tus géneros:")
    for item in stored:
        genres = ", ".join(item.genres) if item.genres else "sin género"
        print(f"- {format_deal(item.deal)} [{genres}]")


if __name__ == "__main__":
    main()
