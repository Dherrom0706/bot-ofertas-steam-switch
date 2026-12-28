"""Scoring explicable de ofertas: TF-IDF por géneros + descuento + mínimo.

Cada juego es un "documento" y sus géneros son las "palabras". El perfil
del usuario es otro documento con sus géneros favoritos. TF-IDF pesa más
los géneros raros en la colección del día (IDF) y la similitud coseno
mide el encaje entre cada juego y el perfil.

La puntuación final mezcla encaje de géneros (65 %), descuento (25 %) y
cercanía al mínimo histórico (10 %). Todo se puede explicar: cada oferta
puntuada guarda sus tres componentes y los géneros que coincidieron.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from .itad import format_deal
from .library import filter_owned
from .storage import StoredDeal, normalize_genre

GENRE_WEIGHT = 0.65
DISCOUNT_WEIGHT = 0.25
HISTORY_WEIGHT = 0.10
MIN_CUT_PERCENT = 30
DIGEST_LIMIT = 5


@dataclass(frozen=True)
class ScoredDeal:
    stored: StoredDeal
    genre_score: float
    discount_score: float
    history_score: float
    total: float
    matched_genres: tuple[str, ...]


def _idf(documents: list[tuple[str, ...]]) -> dict[str, float]:
    """IDF suavizado: los géneros raros en la colección pesan más."""
    total_docs = len(documents)
    doc_frequency: Counter[str] = Counter()
    for document in documents:
        doc_frequency.update(set(document))
    return {
        genre: math.log((1 + total_docs) / (1 + frequency)) + 1.0
        for genre, frequency in doc_frequency.items()
    }


def _tfidf_vector(
    document: tuple[str, ...], idf: dict[str, float]
) -> dict[str, float]:
    if not document:
        return {}
    counts = Counter(document)
    return {
        genre: (count / len(document)) * idf.get(genre, 1.0)
        for genre, count in counts.items()
    }


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    shared = set(left) & set(right)
    numerator = sum(left[genre] * right[genre] for genre in shared)
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return numerator / (left_norm * right_norm)


def _history_score(stored: StoredDeal) -> float:
    deal = stored.deal
    if deal.history_low_amount is None or deal.price_amount <= 0:
        return 0.0
    if deal.price_amount <= deal.history_low_amount:
        return 1.0
    return deal.history_low_amount / deal.price_amount


def score_deals(
    stored_deals: list[StoredDeal],
    preferred_genres: set[str] | frozenset[str],
    min_cut_percent: int = MIN_CUT_PERCENT,
    limit: int = DIGEST_LIMIT,
    owned: set[str] | None = None,
) -> list[ScoredDeal]:
    """Puntúa, filtra por las reglas del digest y devuelve las mejores.

    Los juegos ya poseídos se excluyen antes de puntuar: no ocupan hueco
    en el digest ni influyen en la rareza de géneros del TF-IDF.
    """
    if owned:
        stored_deals, _excluded = filter_owned(stored_deals, owned)
    preferred = {normalize_genre(genre) for genre in preferred_genres}
    documents = [
        tuple(normalize_genre(genre) for genre in item.genres)
        for item in stored_deals
    ]
    idf = _idf(documents)
    profile_vector = _tfidf_vector(tuple(sorted(preferred)), idf)

    scored: list[ScoredDeal] = []
    for item, document in zip(stored_deals, documents):
        genre_score = _cosine(_tfidf_vector(document, idf), profile_vector)
        if genre_score <= 0:
            continue
        if item.deal.cut_percent < min_cut_percent:
            continue
        discount_score = item.deal.cut_percent / 100.0
        history_score = _history_score(item)
        total = (
            GENRE_WEIGHT * genre_score
            + DISCOUNT_WEIGHT * discount_score
            + HISTORY_WEIGHT * history_score
        )
        matched = tuple(sorted(set(document) & preferred))
        scored.append(
            ScoredDeal(
                stored=item,
                genre_score=genre_score,
                discount_score=discount_score,
                history_score=history_score,
                total=total,
                matched_genres=matched,
            )
        )

    scored.sort(
        key=lambda entry: (
            -entry.total,
            -entry.stored.deal.cut_percent,
            entry.stored.deal.price_amount,
            entry.stored.deal.title.lower(),
        )
    )
    return scored[:limit]


def _percent(value: float) -> str:
    return f"{value * 100:.0f} %"


def format_scored(entry: ScoredDeal) -> str:
    """Una línea de digest con la explicación de por qué entra."""
    deal = entry.stored.deal
    genres = ", ".join(entry.matched_genres)
    if deal.history_low_amount is not None and deal.price_amount <= deal.history_low_amount:
        history = "en su mínimo histórico"
    elif deal.history_low_amount is not None:
        history = f"mínimo histórico {deal.history_low_amount:.2f} €".replace(".", ",")
    else:
        history = "sin mínimo histórico conocido"
    return (
        f"{format_deal(deal)} — puntuación {_percent(entry.total)} "
        f"(géneros: {genres}; encaje {_percent(entry.genre_score)}, "
        f"descuento -{deal.cut_percent} %, {history})"
    )
