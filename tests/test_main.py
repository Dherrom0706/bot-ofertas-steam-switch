import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

import main as app
from deals_bot.telegram import TelegramError


class MainTest(unittest.TestCase):
    """Ejecuta el flujo en una carpeta temporal, sin .env ni datos reales."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "data").mkdir()
        for sample in (ROOT / "data").glob("sample_*.json"):
            shutil.copy(sample, root / "data")
        settings = {
            "TELEGRAM_BOT_TOKEN": "123:abc",
            "TELEGRAM_CHAT_ID": "456",
        }
        for patcher in (
            patch.object(app, "ROOT", root),
            patch.object(app, "sync_steam_library"),
            patch.object(
                app, "get_setting", lambda name, _env: settings.get(name, "")
            ),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_app(self, *args, **send):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(app, "send_message", **send) as send_message:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = app.main(list(args))
        return code, out.getvalue(), err.getvalue(), send_message

    def test_without_flag_only_prints(self):
        code, out, _err, send_message = self.run_app()
        self.assertEqual(code, 0)
        self.assertIn("Datos de ejemplo", out)
        self.assertIn("Ofertas purgadas: 0", out)
        self.assertIn("Frostpunk", out)
        send_message.assert_not_called()

    def test_flag_sends_the_printed_digest(self):
        code, out, _err, send_message = self.run_app("--enviar")
        self.assertEqual(code, 0)
        send_message.assert_called_once()
        token, chat_id, text = send_message.call_args.args
        self.assertEqual((token, chat_id), ("123:abc", "456"))
        self.assertIn("Datos de ejemplo", text)
        self.assertIn(text, out)

    def test_expired_deal_is_neither_printed_nor_sent(self):
        path = app.ROOT / "data" / "sample_deals.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        for item in payload["list"]:
            if item["slug"] == "frostpunk":
                item["deal"]["expiry"] = "2000-01-01T00:00:00+00:00"
        path.write_text(json.dumps(payload), encoding="utf-8")

        code, out, _err, send_message = self.run_app("--enviar")

        self.assertEqual(code, 0)
        text = send_message.call_args.args[2]
        self.assertNotIn("Frostpunk", out)
        self.assertNotIn("Frostpunk", text)
        self.assertIn("Ofertas purgadas: 1", out)
        self.assertNotIn("purgadas", text)

    def test_send_failure_returns_error_code(self):
        code, _out, err, _send = self.run_app(
            "--enviar", side_effect=TelegramError("fallo de prueba")
        )
        self.assertEqual(code, 1)
        self.assertIn("fallo de prueba", err)


if __name__ == "__main__":
    unittest.main()
