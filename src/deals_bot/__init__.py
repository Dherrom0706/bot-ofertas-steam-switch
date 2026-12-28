"""Bot personal de ofertas de videojuegos."""

from .itad import Deal, build_deals_request, format_deal, parse_deals

__all__ = ["Deal", "build_deals_request", "format_deal", "parse_deals"]
