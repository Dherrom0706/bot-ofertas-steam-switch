import json
import sys
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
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
    purge_stale_deals,
    save_deals,
)
from deals_bot.scoring import score_deals  # noqa: E402

FIRST_SYNC = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
SECOND_SYNC = FIRST_SYNC + timedelta(days=1)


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


class PurgeStaleDealsTest(unittest.TestCase):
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

    def deal(self, index, expires_at=None):
        return replace(self.deals[index], expires_at=expires_at)

    def save(self, now, *deals):
        save_deals(self.conn, list(deals), self.genres, now=now)

    def titles(self):
        return sorted(item.deal.title for item in list_deals(self.conn))

    def test_expiry_is_saved_and_updated(self) -> None:
        for expires_at in (FIRST_SYNC, SECOND_SYNC, None):
            self.save(FIRST_SYNC, self.deal(0, expires_at))
            self.assertEqual(list_deals(self.conn)[0].deal.expires_at, expires_at)

    def test_expired_deal_never_reaches_digest(self) -> None:
        self.save(
            FIRST_SYNC,
            self.deal(0, FIRST_SYNC - timedelta(days=1)),
            self.deal(1, SECOND_SYNC),
        )

        purge_stale_deals(self.conn, FIRST_SYNC)
        digest = score_deals(list_deals(self.conn), PREFERRED_GENRES)

        self.assertEqual(
            [entry.stored.deal.title for entry in digest], ["Dave the Diver"]
        )

    def test_deal_expiring_exactly_now_is_purged(self) -> None:
        self.save(
            FIRST_SYNC,
            self.deal(0, FIRST_SYNC),
            self.deal(1, FIRST_SYNC + timedelta(seconds=1)),
            self.deal(2),
        )

        self.assertEqual(purge_stale_deals(self.conn, FIRST_SYNC), 1)
        self.assertEqual(self.titles(), ["Dave the Diver", "Deep Rock Galactic"])

    def test_unseen_deal_is_purged_even_if_not_expired(self) -> None:
        later = SECOND_SYNC + timedelta(days=30)
        self.save(FIRST_SYNC, self.deal(0, later), self.deal(1))
        self.save(SECOND_SYNC, self.deal(1))

        self.assertEqual(purge_stale_deals(self.conn, SECOND_SYNC), 1)
        self.assertEqual(self.titles(), ["Dave the Diver"])
        self.assertFalse(self.conn.in_transaction)

    def test_empty_sync_keeps_unexpired_deals(self) -> None:
        self.save(
            FIRST_SYNC,
            self.deal(0),
            self.deal(1, SECOND_SYNC + timedelta(days=1)),
            self.deal(2, SECOND_SYNC - timedelta(hours=1)),
        )
        self.save(SECOND_SYNC)

        self.assertEqual(purge_stale_deals(self.conn, SECOND_SYNC), 1)
        self.assertEqual(self.titles(), ["Dave the Diver", "Hades II"])

    def test_sync_with_only_expired_deals_still_purges_unseen(self) -> None:
        self.save(FIRST_SYNC, self.deal(0))
        self.save(SECOND_SYNC, self.deal(1, FIRST_SYNC))

        self.assertEqual(purge_stale_deals(self.conn, SECOND_SYNC), 2)
        self.assertEqual(self.titles(), [])

    def test_purge_leaves_no_orphan_genres(self) -> None:
        self.save(FIRST_SYNC, *self.deals)
        self.save(SECOND_SYNC, self.deal(0))

        self.assertEqual(purge_stale_deals(self.conn, SECOND_SYNC), 7)
        orphans = self.conn.execute(
            "SELECT COUNT(*) FROM deal_genres "
            "WHERE deal_id NOT IN (SELECT id FROM deals)"
        ).fetchone()[0]
        self.assertEqual(orphans, 0)

    def test_dates_without_timezone_are_taken_as_utc(self) -> None:
        naive = SECOND_SYNC.replace(tzinfo=None)
        self.save(FIRST_SYNC, self.deal(0))
        self.save(naive, self.deal(1))
        stored_at = self.conn.execute(
            "SELECT MAX(updated_at) FROM deals"
        ).fetchone()[0]

        self.assertEqual(stored_at, "2027-01-02T12:00:00.000000+00:00")
        self.assertEqual(purge_stale_deals(self.conn, naive), 1)
        self.assertEqual(self.titles(), ["Dave the Diver"])

    def test_purge_leaves_an_open_transaction_to_the_caller(self) -> None:
        self.save(FIRST_SYNC, self.deal(0))
        self.save(SECOND_SYNC, self.deal(1))
        self.conn.execute("BEGIN")

        self.assertEqual(purge_stale_deals(self.conn, SECOND_SYNC), 1)
        self.assertTrue(self.conn.in_transaction)
        self.conn.rollback()
        self.assertEqual(self.titles(), ["Dave the Diver", "Hades II"])


class MigrationTest(unittest.TestCase):
    def test_init_db_adds_expiry_to_an_old_database(self) -> None:
        conn = connect(":memory:")
        self.addCleanup(conn.close)
        conn.executescript(
            """
            CREATE TABLE deals (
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
            INSERT INTO deals VALUES (
                1, 'sample-hades', 'hades', 'Hades', 'Steam', 1000, 2000,
                'EUR', 50, NULL, '2026-12-29T10:00:00+00:00'
            );
            """
        )

        init_db(conn)
        init_db(conn)

        stored = list_deals(conn)
        self.assertEqual([item.deal.title for item in stored], ["Hades"])
        self.assertIsNone(stored[0].deal.expires_at)


if __name__ == "__main__":
    unittest.main()
