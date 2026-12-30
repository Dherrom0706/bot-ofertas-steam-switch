import http.client
import io
import json
import sys
import traceback
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from deals_bot.telegram import (
    TIMEOUT_SECONDS,
    TelegramError,
    build_message_request,
    send_message,
)

TOKEN = "123456:token-de-ejemplo"
CHAT_ID = "987654"
URLOPEN = "deals_bot.telegram.urllib.request.urlopen"


class TelegramTest(unittest.TestCase):
    def assert_send_fails(self, expected, **urlopen):
        """El envío falla con ese mensaje y la traza no enseña el token."""
        with patch(URLOPEN, **urlopen):
            with self.assertRaises(TelegramError) as caught:
                send_message(TOKEN, CHAT_ID, "hola")
        self.assertIn(expected, str(caught.exception))
        trace = "".join(traceback.format_exception(
            type(caught.exception), caught.exception, None
        ))
        self.assertNotIn(TOKEN, trace)

    def test_request_carries_plain_text(self):
        request = build_message_request(TOKEN, CHAT_ID, "Oferta_1 *a* 5 €")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(
            request.full_url,
            f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        )
        self.assertEqual(
            json.loads(request.data),
            {"chat_id": CHAT_ID, "text": "Oferta_1 *a* 5 €"},
        )

    def test_bad_credentials_never_reach_the_network(self):
        cases = [
            ("", CHAT_ID),
            (TOKEN, ""),
            ("sin-formato", CHAT_ID),
            (f"{TOKEN}/otra ruta", CHAT_ID),
            (TOKEN, "mi-nombre"),
        ]
        with patch(URLOPEN) as urlopen:
            for token, chat_id in cases:
                with self.subTest(token=token, chat_id=chat_id):
                    with self.assertRaises(TelegramError):
                        send_message(token, chat_id, "hola")
        urlopen.assert_not_called()

    def test_send_uses_timeout_and_accepts_ok(self):
        with patch(URLOPEN, return_value=io.BytesIO(b'{"ok": true}')) as urlopen:
            send_message(TOKEN, CHAT_ID, "hola")
        urlopen.assert_called_once()
        self.assertEqual(urlopen.call_args.kwargs["timeout"], TIMEOUT_SECONDS)

    def test_http_200_without_ok_true_fails(self):
        for body in (b'{"ok": false}', b"{}", b'{"ok": "true"}', b"[]"):
            with self.subTest(body=body):
                self.assert_send_fails(
                    "no confirmó", return_value=io.BytesIO(body)
                )

    def test_invalid_json_fails(self):
        for body in (b"<html>", b"\xff\xfe\xfa"):
            with self.subTest(body=body):
                self.assert_send_fails(
                    "no válida", return_value=io.BytesIO(body)
                )

    def test_http_errors_point_to_the_setting(self):
        cases = {
            401: "TELEGRAM_BOT_TOKEN",
            400: "TELEGRAM_CHAT_ID",
            500: "más tarde",
        }
        for status, expected in cases.items():
            with self.subTest(status=status):
                error = urllib.error.HTTPError(
                    f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                    status, f"error {TOKEN}", None, io.BytesIO(b"{}"),
                )
                self.assert_send_fails(expected, side_effect=error)

    def test_network_errors_hide_the_original_text(self):
        errors = [
            urllib.error.URLError(f"fallo en /bot{TOKEN}"),
            TimeoutError(f"timeout en /bot{TOKEN}"),
            http.client.InvalidURL(f"/bot{TOKEN}"),
        ]
        for error in errors:
            with self.subTest(error=type(error).__name__):
                self.assert_send_fails("No se pudo contactar", side_effect=error)


if __name__ == "__main__":
    unittest.main()
