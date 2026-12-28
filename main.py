"""Demo con datos de ejemplo: guardar, puntuar y construir el digest."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from deals_bot import parse_deals  # noqa: E402
from deals_bot.library import (  # noqa: E402
    filter_owned,
    load_owned_keys,
    preferred_owned_path,
)
from deals_bot.scoring import format_scored, score_deals  # noqa: E402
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
        stored = list_deals(conn)
    finally:
        conn.close()

    owned = load_owned_keys(preferred_owned_path(ROOT / "data"))
    _candidates, excluded = filter_owned(stored, owned)
    digest = score_deals(stored, PREFERRED_GENRES, owned=owned)

    print("Datos de ejemplo (no son precios reales).")
    print(
        f"Digest de hoy: {len(digest)} ofertas de {len(stored)} revisadas "
        f"({len(excluded)} excluidas por ya poseídas)"
    )
    for position, entry in enumerate(digest, start=1):
        print(f"{position}. {format_scored(entry)}")


if __name__ == "__main__":
    main()
