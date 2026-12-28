import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from deals_bot.config import load_env
from deals_bot.library import load_owned_keys
from deals_bot.steam import (
    SteamError,
    SteamGame,
    build_owned_games_url,
    merge_owned_entries,
    parse_owned_games,
    sync_owned_games,
)


class SteamTest(unittest.TestCase):
    def test_build_url_requests_appinfo(self):
        url = build_owned_games_url("clave", "76561198000000000")
        self.assertIn("GetOwnedGames", url)
        self.assertIn("include_appinfo=1", url)
        self.assertIn("steamid=76561198000000000", url)

    def test_build_url_rejects_bad_credentials(self):
        with self.assertRaises(SteamError):
            build_owned_games_url("", "76561198000000000")
        with self.assertRaises(SteamError):
            build_owned_games_url("clave", "mi-nombre")

    def test_parse_owned_games(self):
        payload = {
            "response": {
                "game_count": 2,
                "games": [
                    {"appid": 1145350, "name": "Hades II"},
                    {"appid": 1868140, "name": "DAVE THE DIVER"},
                    {"appid": 1},
                ],
            }
        }
        games = parse_owned_games(payload)
        self.assertEqual([game.title for game in games], ["Hades II", "DAVE THE DIVER"])

    def test_parse_empty_response_raises(self):
        with self.assertRaises(SteamError):
            parse_owned_games({"response": {}})

    def test_merge_keeps_manual_entries(self):
        existing = [
            "Mario Kart World",
            {"title": "Juego viejo", "appid": 9, "source": "steam"},
        ]
        merged = merge_owned_entries(
            existing, [SteamGame(appid=1145350, title="Hades II")]
        )
        titles = [
            entry if isinstance(entry, str) else entry["title"]
            for entry in merged
        ]
        self.assertEqual(titles, ["Mario Kart World", "Hades II"])

    def test_sync_writes_owned_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "owned_games.json"
            path.write_text(
                json.dumps({"owned": ["Mario Kart World"]}), encoding="utf-8"
            )
            count = sync_owned_games(
                path, [SteamGame(appid=1145350, title="Hades II")]
            )
            self.assertEqual(count, 1)
            self.assertEqual(
                load_owned_keys(path), {"mario kart world", "hades ii"}
            )

    def test_load_env_ignores_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".env"
            path.write_text(
                "# comentario\nSTEAM_API_KEY=abc\nSTEAM_ID64='123'\n",
                encoding="utf-8",
            )
            self.assertEqual(
                load_env(path),
                {"STEAM_API_KEY": "abc", "STEAM_ID64": "123"},
            )


if __name__ == "__main__":
    unittest.main()
