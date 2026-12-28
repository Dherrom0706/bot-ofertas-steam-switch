import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from deals_bot.itad import Deal
from deals_bot.scoring import format_scored, score_deals
from deals_bot.storage import PREFERRED_GENRES, StoredDeal


def stored(slug, title, price, regular, cut, low, genres):
    deal = Deal(
        game_id=f"sample-{slug}",
        slug=slug,
        title=title,
        shop_name="Steam",
        price_amount=price,
        regular_amount=regular,
        currency="EUR",
        cut_percent=cut,
        history_low_amount=low,
    )
    return StoredDeal(deal=deal, genres=tuple(genres))


class ScoreDealsTest(unittest.TestCase):
    def test_genre_match_beats_bigger_discount_without_match(self):
        deals = [
            stored("fc", "FC", 10.0, 50.0, 80, 10.0, ["sports"]),
            stored("hades", "Hades", 20.0, 30.0, 33, 18.0, ["roguelike"]),
        ]
        digest = score_deals(deals, PREFERRED_GENRES)
        self.assertEqual([entry.stored.deal.slug for entry in digest], ["hades"])

    def test_minimum_cut_and_limit_apply(self):
        deals = [
            stored(f"g{i}", f"Game {i}", 10.0, 20.0, 50, 10.0, ["cozy"])
            for i in range(7)
        ]
        deals.append(
            stored("cheap-cut", "Cheap Cut", 18.0, 20.0, 10, 18.0, ["cozy"])
        )
        digest = score_deals(deals, PREFERRED_GENRES)
        self.assertEqual(len(digest), 5)
        self.assertNotIn(
            "cheap-cut", [entry.stored.deal.slug for entry in digest]
        )

    def test_rare_genre_weighs_more_than_common_genre(self):
        deals = [
            stored("s1", "Shooter 1", 10.0, 20.0, 50, 10.0, ["shooter"]),
            stored("s2", "Shooter 2", 10.0, 20.0, 50, 10.0, ["shooter"]),
            stored("s3", "Shooter 3", 10.0, 20.0, 50, 10.0, ["shooter"]),
            stored(
                "x1",
                "Extraction 1",
                10.0,
                20.0,
                50,
                10.0,
                ["extraction-shooter"],
            ),
        ]
        digest = score_deals(deals, PREFERRED_GENRES, limit=4)
        by_slug = {entry.stored.deal.slug: entry for entry in digest}
        self.assertGreater(
            by_slug["x1"].genre_score, by_slug["s1"].genre_score
        )

    def test_history_low_and_explanation(self):
        deals = [
            stored("drg", "Deep Rock", 8.99, 29.99, 70, 8.99, ["shooter"])
        ]
        digest = score_deals(deals, PREFERRED_GENRES)
        self.assertEqual(digest[0].history_score, 1.0)
        text = format_scored(digest[0])
        self.assertIn("géneros: shooter", text)
        self.assertIn("mínimo histórico", text)
        self.assertIn("puntuación", text)


if __name__ == "__main__":
    unittest.main()
