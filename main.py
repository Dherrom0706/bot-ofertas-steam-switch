"""Demo con datos de ejemplo: guardar, puntuar y construir el digest."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from deals_bot import parse_deals  # noqa: E402
from deals_bot.config import get_setting  # noqa: E402
from deals_bot.library import (  # noqa: E402
    filter_owned,
    load_owned_keys,
    preferred_owned_path,
)
from deals_bot.scoring import format_scored, score_deals  # noqa: E402
from deals_bot.steam import SteamError, fetch_owned_games, sync_owned_games  # noqa: E402
from deals_bot.storage import (  # noqa: E402
    PREFERRED_GENRES,
    connect,
    init_db,
    list_deals,
    save_deals,
)


def sync_steam_library() -> None:
    """Si hay credenciales locales, actualiza la lista de poseídos."""
    env_file = ROOT / ".env"
    api_key = get_setting("STEAM_API_KEY", env_file)
    steam_id64 = get_setting("STEAM_ID64", env_file)
    if not api_key or not steam_id64:
        print("Sin credenciales de Steam en .env: uso la lista local.")
        return
    try:
        games = fetch_owned_games(api_key, steam_id64)
        count = sync_owned_games(ROOT / "data" / "owned_games.json", games)
    except SteamError as error:
        print(f"Aviso: {error} Sigo con la lista local.")
        return
    print(f"Biblioteca de Steam sincronizada: {count} juegos.")


def main() -> None:
    sync_steam_library()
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
