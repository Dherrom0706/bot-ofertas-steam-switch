import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from deals_bot.digest import EMPTY_NOTICE, SAMPLE_NOTICE, build_digest
from deals_bot.itad import Deal
from deals_bot.scoring import format_scored, score_deals
from deals_bot.storage import PREFERRED_GENRES, StoredDeal


def scored_entries():
    deal = Deal(
        game_id="sample-hades",
        slug="hades",
        title="Hades",
        shop_name="Steam",
        price_amount=10.0,
        regular_amount=20.0,
        currency="EUR",
        cut_percent=50,
        history_low_amount=10.0,
    )
    return score_deals(
        [StoredDeal(deal=deal, genres=("roguelike",))], PREFERRED_GENRES
    )


class DigestTest(unittest.TestCase):
    def test_lists_numbered_deals(self):
        entries = scored_entries()
        lines = build_digest(entries, reviewed=4, excluded=1).splitlines()
        self.assertEqual(
            lines[0],
            "Digest de hoy: 1 ofertas de 4 revisadas "
            "(1 excluidas por ya poseídas)",
        )
        self.assertEqual(lines[1], f"1. {format_scored(entries[0])}")

    def test_empty_digest_says_so(self):
        text = build_digest([], reviewed=4, excluded=1)
        self.assertTrue(text.startswith(EMPTY_NOTICE))

    def test_sample_notice_only_with_sample_data(self):
        self.assertEqual(
            build_digest([], 0, 0, sample=True).splitlines()[0], SAMPLE_NOTICE
        )
        self.assertNotIn(SAMPLE_NOTICE, build_digest([], 0, 0))


if __name__ == "__main__":
    unittest.main()
