"""Biblioteca del usuario: juegos ya poseídos que el digest debe excluir.

La lista real vive en ``data/owned_games.json``, fuera de Git: es un dato
personal y el repositorio es público. En el repo solo va una lista de
ejemplo (``data/sample_owned.json``) para la demo y las pruebas.

Los nombres se normalizan para que el slug de IsThereAnyDeal
(``stardew-valley``) y el título de la biblioteca (``Stardew Valley``)
cuenten como el mismo juego.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Iterable

from .storage import StoredDeal


def normalize_title(value: str) -> str:
    """Minúsculas, sin acentos ni signos: 'Hades II' -> 'hades ii'."""
    decomposed = unicodedata.normalize("NFKD", value)
    without_accents = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    cleaned = re.sub(r"[^a-z0-9]+", " ", without_accents.lower())
    return " ".join(cleaned.split())


def owned_keys(entries: Iterable[object]) -> set[str]:
    """Claves normalizadas desde títulos, slugs o dicts con slug/title."""
    keys: set[str] = set()
    for entry in entries:
        if isinstance(entry, str):
            keys.add(normalize_title(entry))
        elif isinstance(entry, dict):
            for field in ("slug", "title", "name"):
                value = entry.get(field)
                if isinstance(value, str) and value.strip():
                    keys.add(normalize_title(value))
    keys.discard("")
    return keys


def preferred_owned_path(data_dir: Path) -> Path:
    """La lista real local manda; si no existe, se usa la de ejemplo."""
    real = data_dir / "owned_games.json"
    if real.exists():
        return real
    return data_dir / "sample_owned.json"


def load_owned_keys(path: Path) -> set[str]:
    """Carga la lista de poseídos; si el archivo no existe, conjunto vacío."""
    if not path.exists():
        return set()
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        entries = payload.get("owned", [])
    else:
        entries = payload
    if not isinstance(entries, list):
        return set()
    return owned_keys(entries)


def is_owned(stored: StoredDeal, keys: set[str]) -> bool:
    return (
        normalize_title(stored.deal.slug) in keys
        or normalize_title(stored.deal.title) in keys
    )


def filter_owned(
    stored_deals: list[StoredDeal], keys: set[str]
) -> tuple[list[StoredDeal], list[StoredDeal]]:
    """Separa candidatos y excluidos por ya poseídos."""
    candidates: list[StoredDeal] = []
    excluded: list[StoredDeal] = []
    for item in stored_deals:
        if is_owned(item, keys):
            excluded.append(item)
        else:
            candidates.append(item)
    return candidates, excluded
