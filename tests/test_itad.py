import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from deals_bot import build_deals_request, format_deal, parse_deals  # noqa: E402


class ParseDealsTest(unittest.TestCase):
    def setUp(self) -> None:
        payload = json.loads(
            (ROOT / "data" / "sample_deals.json").read_text(encoding="utf-8")
        )
        self.deals = parse_deals(payload)

    def test_parses_sample_deals_in_euros(self) -> None:
        self.assertEqual(len(self.deals), 3)
        self.assertEqual(self.deals[0].title, "Hades II")
        self.assertEqual(self.deals[0].shop_name, "Steam")
        self.assertEqual(self.deals[0].price_amount, 19.99)
        self.assertEqual(self.deals[0].currency, "EUR")
        self.assertEqual(self.deals[0].history_low_amount, 17.49)

    def test_formats_deal_for_digest(self) -> None:
        self.assertEqual(
            format_deal(self.deals[0]),
            "Hades II — Steam: 19,99 € (antes 29,99 €, -33 %; "
            "mínimo histórico 17,49 €)",
        )

    def test_empty_list_is_valid(self) -> None:
        self.assertEqual(parse_deals({"list": []}), [])


class BuildDealsRequestTest(unittest.TestCase):
    def test_request_uses_spain_and_api_key_header(self) -> None:
        request = build_deals_request("clave-de-prueba", country="es", limit=20)

        self.assertEqual(request.method, "GET")
        self.assertEqual(request.params["country"], "ES")
        self.assertEqual(request.params["limit"], 20)
        self.assertEqual(request.headers["ITAD-API-Key"], "clave-de-prueba")

    def test_request_requires_api_key(self) -> None:
        with self.assertRaises(ValueError):
            build_deals_request("")


if __name__ == "__main__":
    unittest.main()
