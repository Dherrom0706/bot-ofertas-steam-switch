"""Sincronización de la biblioteca de Steam con la lista local de poseídos.

Usa GetOwnedGames de la Steam Web API con include_appinfo para traer los
nombres. La biblioteca se fusiona con ``data/owned_games.json`` sin borrar
las entradas manuales (por ejemplo, juegos de Switch 2 añadidos a mano):
solo se reemplazan las entradas marcadas con ``source: steam``.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .library import normalize_title

STEAM_API_URL = "https://api.steampowered.com/IPlayerService/GetOwnedGames/v1/"


class SteamError(RuntimeError):
    """Steam no devolvió la biblioteca o las credenciales no valen."""


@dataclass(frozen=True)
class SteamGame:
    appid: int
    title: str


def build_owned_games_url(api_key: str, steam_id64: str) -> str:
    if not api_key.strip():
        raise SteamError("Falta STEAM_API_KEY en el .env local.")
    if not steam_id64.strip().isdigit():
        raise SteamError("STEAM_ID64 debe ser el número largo de tu perfil.")
    params = {
        "key": api_key.strip(),
        "steamid": steam_id64.strip(),
        "include_appinfo": "1",
        "include_played_free_games": "1",
        "format": "json",
    }
    return f"{STEAM_API_URL}?{urllib.parse.urlencode(params)}"


def parse_owned_games(payload: dict) -> list[SteamGame]:
    response = payload.get("response") if isinstance(payload, dict) else None
    games = response.get("games") if isinstance(response, dict) else None
    if not isinstance(games, list):
        raise SteamError(
            "Steam no devolvió juegos: revisa la clave, el SteamID64 y "
            "que los detalles de juegos de tu perfil sean visibles."
        )
    parsed: list[SteamGame] = []
    for game in games:
        if not isinstance(game, dict):
            continue
        name = game.get("name")
        appid = game.get("appid")
        if isinstance(name, str) and name.strip() and isinstance(appid, int):
            parsed.append(SteamGame(appid=appid, title=name.strip()))
    return parsed


def fetch_owned_games(api_key: str, steam_id64: str) -> list[SteamGame]:
    url = build_owned_games_url(api_key, steam_id64)
    request = urllib.request.Request(
        url, headers={"User-Agent": "bot-ofertas-steam-switch/0.1"}
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except SteamError:
        raise
    except Exception as error:  # red, HTTP o JSON inválido
        raise SteamError(f"No se pudo hablar con Steam: {error}") from error
    return parse_owned_games(payload)


def _load_entries(path: Path) -> list[object]:
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    entries = payload.get("owned", []) if isinstance(payload, dict) else payload
    return entries if isinstance(entries, list) else []


def merge_owned_entries(
    existing: list[object], steam_games: list[SteamGame]
) -> list[object]:
    """Entradas manuales intactas + biblioteca de Steam actualizada."""
    manual = [
        entry
        for entry in existing
        if not (isinstance(entry, dict) and entry.get("source") == "steam")
    ]
    manual_keys = {
        normalize_title(entry)
        for entry in manual
        if isinstance(entry, str)
    } | {
        normalize_title(str(entry.get("title", "")))
        for entry in manual
        if isinstance(entry, dict)
    }
    steam_entries = [
        {"title": game.title, "appid": game.appid, "source": "steam"}
        for game in sorted(steam_games, key=lambda game: game.title.lower())
        if normalize_title(game.title) not in manual_keys
    ]
    return manual + steam_entries


def sync_owned_games(path: Path, steam_games: list[SteamGame]) -> int:
    """Escribe la lista fusionada y devuelve cuántos juegos de Steam hay."""
    merged = merge_owned_entries(_load_entries(path), steam_games)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"owned": merged}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return len(steam_games)
