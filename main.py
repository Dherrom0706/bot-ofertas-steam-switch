"""Demo con datos de ejemplo: guardar, puntuar y construir el digest.

Con ``--enviar`` manda además el digest por Telegram.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from deals_bot import parse_deals  # noqa: E402
from deals_bot.config import get_setting  # noqa: E402
from deals_bot.digest import build_digest  # noqa: E402
from deals_bot.library import (  # noqa: E402
    filter_owned,
    load_owned_keys,
    preferred_owned_path,
)
from deals_bot.scoring import score_deals  # noqa: E402
from deals_bot.steam import SteamError, fetch_owned_games, sync_owned_games  # noqa: E402
from deals_bot.storage import (  # noqa: E402
    PREFERRED_GENRES,
    connect,
    init_db,
    list_deals,
    purge_stale_deals,
    save_deals,
)
from deals_bot.telegram import TelegramError, send_message  # noqa: E402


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


def send_digest(text: str) -> bool:
    """Manda el digest por Telegram; si falla, avisa y devuelve False."""
    env_file = ROOT / ".env"
    try:
        send_message(
            get_setting("TELEGRAM_BOT_TOKEN", env_file),
            get_setting("TELEGRAM_CHAT_ID", env_file),
            text,
        )
    except TelegramError as error:
        print(f"Error: {error}", file=sys.stderr)
        return False
    print("Digest enviado por Telegram.")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Digest diario de ofertas.")
    parser.add_argument(
        "--enviar", action="store_true", help="manda el digest por Telegram"
    )
    args = parser.parse_args(argv)

    sync_steam_library()
    payload = json.loads(
        (ROOT / "data" / "sample_deals.json").read_text(encoding="utf-8")
    )
    genres_by_slug = json.loads(
        (ROOT / "data" / "sample_genres.json").read_text(encoding="utf-8")
    )
    deals = parse_deals(payload)

    now = datetime.now(timezone.utc)

    conn = connect(ROOT / "data" / "deals.db")
    try:
        init_db(conn)
        save_deals(conn, deals, genres_by_slug, now=now)
        purged = purge_stale_deals(conn, now)
        stored = list_deals(conn)
    finally:
        conn.close()

    owned = load_owned_keys(preferred_owned_path(ROOT / "data"))
    _candidates, excluded = filter_owned(stored, owned)
    digest = score_deals(stored, PREFERRED_GENRES, owned=owned)

    text = build_digest(digest, len(stored), len(excluded), sample=True)
    print(f"Ofertas purgadas: {purged}")
    print(text)
    if args.enviar and not send_digest(text):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
