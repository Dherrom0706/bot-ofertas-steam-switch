import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from deals_bot.itad import Deal
from deals_bot.library import (
    filter_owned,
    load_owned_keys,
    normalize_title,
    owned_keys,
    preferred_owned_path,
)
from deals_bot.scoring import score_deals
from deals_bot.storage import PREFERRED_GENRES, StoredDeal


def stored(slug, title, genres):
    deal = Deal(
        game_id=f"sample-{slug}",
        slug=slug,
        title=title,
        shop_name="Steam",
        price_amount=10.0,
        regular_amount=20.0,
        currency="EUR",
        cut_percent=50,
        history_low_amount=10.0,
    )
    return StoredDeal(deal=deal, genres=tuple(genres))


class LibraryTest(unittest.TestCase):
    def test_normalize_title_matches_slug_and_title(self):
        self.assertEqual(
            normalize_title("Stardew Valley"), normalize_title("stardew-valley")
        )
        self.assertEqual(normalize_title("Hades II"), "hades ii")

    def test_owned_keys_accept_titles_slugs_and_dicts(self):
        keys = owned_keys(
            ["Deep Rock Galactic", {"slug": "stardew-valley"}, {"title": "Balatro"}]
        )
        self.assertEqual(
            keys, {"deep rock galactic", "stardew valley", "balatro"}
        )

    def test_load_missing_file_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_owned_keys(Path(tmp) / "no.json"), set())

    def test_load_owned_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "owned.json"
            path.write_text(json.dumps({"owned": ["Balatro"]}), encoding="utf-8")
            self.assertEqual(load_owned_keys(path), {"balatro"})

    def test_preferred_owned_path_prefers_real_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            self.assertEqual(
                preferred_owned_path(data_dir).name, "sample_owned.json"
            )
            (data_dir / "owned_games.json").write_text(
                '{"owned": []}', encoding="utf-8"
            )
            self.assertEqual(
                preferred_owned_path(data_dir).name, "owned_games.json"
            )

    def test_filter_owned_separates_candidates(self):
        deals = [
            stored("balatro", "Balatro", ["roguelike"]),
            stored("stardew-valley", "Stardew Valley", ["cozy"]),
        ]
        candidates, excluded = filter_owned(deals, {"stardew valley"})
        self.assertEqual([item.deal.slug for item in candidates], ["balatro"])
        self.assertEqual(
            [item.deal.slug for item in excluded], ["stardew-valley"]
        )

    def test_scoring_excludes_owned_before_digest(self):
        deals = [
            stored("stardew-valley", "Stardew Valley", ["cozy"]),
            stored("balatro", "Balatro", ["roguelike"]),
        ]
        digest = score_deals(
            deals, PREFERRED_GENRES, owned={"stardew valley"}
        )
        self.assertEqual(
            [entry.stored.deal.slug for entry in digest], ["balatro"]
        )


if __name__ == "__main__":
    unittest.main()
