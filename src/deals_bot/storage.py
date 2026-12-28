"""Persistencia SQLite y filtro por géneros.

Las ofertas se guardan por juego y tienda: el mismo juego puede estar en
oferta en varias tiendas a la vez. Los géneros van en una tabla aparte
porque un juego puede pertenecer a varios, y porque la respuesta de
IsThereAnyDeal no los trae: llegarán de otra fuente.
"""

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .itad import Deal

PREFERRED_GENRES = frozenset(
    {
        "roguelike",
        "roguelite",
        "survival",
        "shooter",
        "cozy",
        "extraction-shooter",
    }
)


@dataclass(frozen=True)
class StoredDeal:
    deal: Deal
    genres: tuple[str, ...]


def normalize_genre(genre: str) -> str:
    """Deja un género en forma canónica: minúsculas y guiones."""
    return "-".join(genre.strip().lower().replace("_", " ").split())


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS deals (
            id INTEGER PRIMARY KEY,
            game_id TEXT NOT NULL,
            slug TEXT NOT NULL,
            title TEXT NOT NULL,
            shop_name TEXT NOT NULL,
            price_cents INTEGER NOT NULL,
            regular_cents INTEGER NOT NULL,
            currency TEXT NOT NULL,
            cut_percent INTEGER NOT NULL,
            history_low_cents INTEGER,
            updated_at TEXT NOT NULL,
            UNIQUE (game_id, shop_name)
        );

        CREATE TABLE IF NOT EXISTS deal_genres (
            deal_id INTEGER NOT NULL REFERENCES deals (id) ON DELETE CASCADE,
            genre TEXT NOT NULL,
            PRIMARY KEY (deal_id, genre)
        );
        """
    )
    conn.commit()


def _to_cents(amount: float) -> int:
    return round(amount * 100)


def save_deals(
    conn: sqlite3.Connection,
    deals: list[Deal],
    genres_by_slug: dict[str, list[str]],
) -> None:
    """Guarda ofertas actualizando las que ya existan, sin duplicar."""
    now = datetime.now(timezone.utc).isoformat()
    with conn:
        for deal in deals:
            cursor = conn.execute(
                """
                INSERT INTO deals (
                    game_id, slug, title, shop_name, price_cents,
                    regular_cents, currency, cut_percent,
                    history_low_cents, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (game_id, shop_name) DO UPDATE SET
                    slug = excluded.slug,
                    title = excluded.title,
                    price_cents = excluded.price_cents,
                    regular_cents = excluded.regular_cents,
                    currency = excluded.currency,
                    cut_percent = excluded.cut_percent,
                    history_low_cents = excluded.history_low_cents,
                    updated_at = excluded.updated_at
                RETURNING id
                """,
                (
                    deal.game_id,
                    deal.slug,
                    deal.title,
                    deal.shop_name,
                    _to_cents(deal.price_amount),
                    _to_cents(deal.regular_amount),
                    deal.currency,
                    deal.cut_percent,
                    (
                        _to_cents(deal.history_low_amount)
                        if deal.history_low_amount is not None
                        else None
                    ),
                    now,
                ),
            )
            deal_id = cursor.fetchone()[0]

            genres = {
                normalize_genre(genre)
                for genre in genres_by_slug.get(deal.slug, [])
                if genre.strip()
            }
            conn.execute("DELETE FROM deal_genres WHERE deal_id = ?", (deal_id,))
            conn.executemany(
                "INSERT INTO deal_genres (deal_id, genre) VALUES (?, ?)",
                [(deal_id, genre) for genre in sorted(genres)],
            )


def list_deals(
    conn: sqlite3.Connection,
    genres: set[str] | frozenset[str] | None = None,
) -> list[StoredDeal]:
    """Lista ofertas, opcionalmente solo las de los géneros indicados."""
    query = """
        SELECT
            d.*,
            GROUP_CONCAT(g.genre, ',') AS genres_csv
        FROM deals AS d
        LEFT JOIN deal_genres AS g ON g.deal_id = d.id
    """
    params: list[str] = []
    if genres:
        normalized = sorted({normalize_genre(genre) for genre in genres})
        placeholders = ", ".join("?" for _ in normalized)
        query += f"""
            WHERE d.id IN (
                SELECT deal_id FROM deal_genres WHERE genre IN ({placeholders})
            )
        """
        params.extend(normalized)
    query += """
        GROUP BY d.id
        ORDER BY d.cut_percent DESC, d.price_cents ASC, d.title ASC
    """

    stored: list[StoredDeal] = []
    for row in conn.execute(query, params):
        genres_csv = row["genres_csv"] or ""
        stored.append(
            StoredDeal(
                deal=Deal(
                    game_id=row["game_id"],
                    slug=row["slug"],
                    title=row["title"],
                    shop_name=row["shop_name"],
                    price_amount=row["price_cents"] / 100,
                    regular_amount=row["regular_cents"] / 100,
                    currency=row["currency"],
                    cut_percent=row["cut_percent"],
                    history_low_amount=(
                        row["history_low_cents"] / 100
                        if row["history_low_cents"] is not None
                        else None
                    ),
                ),
                genres=tuple(genres_csv.split(",")) if genres_csv else (),
            )
        )
    return stored
