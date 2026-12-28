import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from deals_bot import parse_deals  # noqa: E402
from deals_bot.storage import (  # noqa: E402
    PREFERRED_GENRES,
    connect,
    init_db,
    list_deals,
    normalize_genre,
    save_deals,
)


class StorageTest(unittest.TestCase):
    def setUp(self) -> None:
        payload = json.loads(
            (ROOT / "data" / "sample_deals.json").read_text(encoding="utf-8")
        )
        self.deals = parse_deals(payload)
        self.genres = json.loads(
            (ROOT / "data" / "sample_genres.json").read_text(encoding="utf-8")
        )
        self.conn = connect(":memory:")
        init_db(self.conn)

    def tearDown(self) -> None:
        self.conn.close()

    def test_saves_and_lists_deals_with_genres(self) -> None:
        save_deals(self.conn, self.deals, self.genres)

        stored = list_deals(self.conn)

        self.assertEqual(len(stored), 8)
        by_title = {item.deal.title: item for item in stored}
        self.assertEqual(by_title["Hades II"].genres, ("action", "roguelike"))
        self.assertEqual(by_title["Hades II"].deal.price_amount, 19.99)
        self.assertEqual(by_title["Dave the Diver"].genres, ("cozy", "simulation"))

    def test_saving_again_updates_instead_of_duplicating(self) -> None:
        save_deals(self.conn, self.deals, self.genres)
        cheaper = replace(self.deals[0], price_amount=14.99, cut_percent=50)
        save_deals(self.conn, [cheaper], self.genres)

        stored = list_deals(self.conn)

        self.assertEqual(len(stored), 8)
        hades = next(item for item in stored if item.deal.title == "Hades II")
        self.assertEqual(hades.deal.price_amount, 14.99)
        self.assertEqual(hades.deal.cut_percent, 50)

    def test_filters_by_genre(self) -> None:
        save_deals(self.conn, self.deals, self.genres)

        cozy = list_deals(self.conn, genres={"cozy"})
        preferred = list_deals(self.conn, genres=set(PREFERRED_GENRES))

        self.assertEqual([item.deal.title for item in cozy], ["Dave the Diver", "Stardew Valley"])
        self.assertEqual(len(preferred), 7)

    def test_normalizes_genre_names(self) -> None:
        self.assertEqual(normalize_genre(" Extraction Shooter "), "extraction-shooter")
        self.assertEqual(normalize_genre("ROGUELITE"), "roguelite")


if __name__ == "__main__":
    unittest.main()
