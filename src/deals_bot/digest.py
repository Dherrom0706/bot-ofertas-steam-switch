"""Texto del digest diario, el mismo para la consola y para el móvil."""

from __future__ import annotations

from .scoring import ScoredDeal, format_scored

SAMPLE_NOTICE = "Datos de ejemplo (no son precios reales)."
EMPTY_NOTICE = "Hoy no hay ofertas para ti."


def build_digest(
    entries: list[ScoredDeal],
    reviewed: int,
    excluded: int,
    sample: bool = False,
) -> str:
    """Compone el digest en texto plano, también cuando no hay ofertas."""
    lines = [SAMPLE_NOTICE] if sample else []
    summary = f"{reviewed} revisadas ({excluded} excluidas por ya poseídas)"
    if entries:
        lines.append(f"Digest de hoy: {len(entries)} ofertas de {summary}")
    else:
        lines.append(f"{EMPTY_NOTICE} {summary}")
    lines.extend(
        f"{position}. {format_scored(entry)}"
        for position, entry in enumerate(entries, start=1)
    )
    return "\n".join(lines)
