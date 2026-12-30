"""Cliente y parser mínimos para la API de IsThereAnyDeal.

Este primer corte no hace llamadas de red: el registro de nuevas apps está
pausado hasta el primer trimestre de 2027. Deja preparadas la construcción de
la petición y la interpretación de la respuesta para enchufar la clave real
cuando esté disponible.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

DEALS_URL = "https://api.isthereanydeal.com/deals/v2"


@dataclass(frozen=True)
class Deal:
    game_id: str
    slug: str
    title: str
    shop_name: str
    price_amount: float
    regular_amount: float
    currency: str
    cut_percent: int
    history_low_amount: float | None
    expires_at: datetime | None = None


@dataclass(frozen=True)
class RequestSpec:
    method: str
    url: str
    params: dict[str, Any]
    headers: dict[str, str]


def build_deals_request(
    api_key: str,
    country: str = "ES",
    limit: int = 20,
    offset: int = 0,
) -> RequestSpec:
    """Prepara la petición de ofertas sin enviarla todavía."""
    if not api_key.strip():
        raise ValueError("Falta la clave de IsThereAnyDeal")
    if len(country) != 2:
        raise ValueError("El país debe ser un código ISO de dos letras")
    if not 1 <= limit <= 200:
        raise ValueError("El límite debe estar entre 1 y 200")
    if offset < 0:
        raise ValueError("El desplazamiento no puede ser negativo")

    return RequestSpec(
        method="GET",
        url=DEALS_URL,
        params={
            "country": country.upper(),
            "limit": limit,
            "offset": offset,
        },
        headers={"ITAD-API-Key": api_key},
    )


def to_utc(moment: datetime) -> datetime:
    """Pasa una fecha a UTC; si llega sin zona horaria, la da por UTC."""
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _parse_expiry(value: Any, slug: str) -> datetime | None:
    """Interpreta la caducidad; None significa que la oferta no la tiene."""
    if value is None:
        return None
    if isinstance(value, str):
        # Python 3.10 no admite el sufijo Z en fromisoformat.
        text = value[:-1] + "+00:00" if value.endswith("Z") else value
        try:
            return to_utc(datetime.fromisoformat(text))
        except (ValueError, OverflowError):
            pass
    raise ValueError(f"Fecha de caducidad no válida en «{slug}»: {value!r}")


def parse_deals(payload: dict[str, Any]) -> list[Deal]:
    """Convierte la respuesta de ofertas en objetos Deal."""
    raw_deals = payload.get("list")
    if not isinstance(raw_deals, list):
        raise ValueError("La respuesta no contiene una lista de ofertas")

    deals: list[Deal] = []
    for item in raw_deals:
        deal = item["deal"]
        price = deal["price"]
        regular = deal["regular"]
        history_low = deal.get("historyLow")

        deals.append(
            Deal(
                game_id=str(item["id"]),
                slug=str(item["slug"]),
                title=str(item["title"]),
                shop_name=str(deal["shop"]["name"]),
                price_amount=float(price["amount"]),
                regular_amount=float(regular["amount"]),
                currency=str(price["currency"]),
                cut_percent=int(deal["cut"]),
                history_low_amount=(
                    float(history_low["amount"]) if history_low else None
                ),
                expires_at=_parse_expiry(deal.get("expiry"), item["slug"]),
            )
        )

    return deals


def format_money(amount: float, currency: str) -> str:
    formatted = f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if currency == "EUR":
        return f"{formatted} €"
    return f"{formatted} {currency}"


def format_deal(deal: Deal) -> str:
    text = (
        f"{deal.title} — {deal.shop_name}: "
        f"{format_money(deal.price_amount, deal.currency)} "
        f"(antes {format_money(deal.regular_amount, deal.currency)}, "
        f"-{deal.cut_percent} %"
    )
    if deal.history_low_amount is not None:
        text += (
            f"; mínimo histórico "
            f"{format_money(deal.history_low_amount, deal.currency)}"
        )
    return text + ")"
