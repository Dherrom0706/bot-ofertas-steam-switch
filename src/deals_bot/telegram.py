"""Envío del digest por Telegram con el método sendMessage de su Bot API.

La API lleva el token en la URL. Por eso los errores nunca incluyen la URL
ni el texto de la excepción original: podrían acabar en un log.
"""

from __future__ import annotations

import http.client
import json
import re
import urllib.error
import urllib.request

TELEGRAM_API_URL = "https://api.telegram.org"
TIMEOUT_SECONDS = 15

_TOKEN_PATTERN = re.compile(r"[0-9]+:[A-Za-z0-9_-]+")
_CHAT_ID_PATTERN = re.compile(r"-?[0-9]+")


class TelegramError(RuntimeError):
    """El mensaje no se pudo enviar o las credenciales no valen."""


def build_message_request(
    token: str, chat_id: str, text: str
) -> urllib.request.Request:
    """Valida las credenciales y prepara la petición sin enviarla."""
    token = token.strip()
    chat_id = chat_id.strip()
    if not token or not chat_id:
        raise TelegramError(
            "Faltan TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID en el .env local."
        )
    if not _TOKEN_PATTERN.fullmatch(token):
        raise TelegramError("TELEGRAM_BOT_TOKEN no tiene el formato de BotFather.")
    if not _CHAT_ID_PATTERN.fullmatch(chat_id):
        raise TelegramError("TELEGRAM_CHAT_ID debe ser un número.")
    # Sin parse_mode: el texto va plano y ningún título puede romper el formato.
    body = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    return urllib.request.Request(
        f"{TELEGRAM_API_URL}/bot{token}/sendMessage",
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "bot-ofertas-steam-switch/0.1",
        },
        method="POST",
    )


def _http_error_message(status: int) -> str:
    if status in (401, 404):
        hint = "revisa TELEGRAM_BOT_TOKEN."
    elif status in (400, 403):
        hint = "revisa TELEGRAM_CHAT_ID y que hayas iniciado el chat con el bot."
    else:
        hint = "inténtalo más tarde."
    return f"Telegram rechazó el mensaje (HTTP {status}): {hint}"


def send_message(token: str, chat_id: str, text: str) -> None:
    """Envía el texto; si Telegram no lo confirma, lanza TelegramError."""
    request = build_message_request(token, chat_id, text)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        error.close()
        raise TelegramError(_http_error_message(error.code)) from None
    except (OSError, http.client.HTTPException):  # red, TLS o timeout
        raise TelegramError("No se pudo contactar con Telegram.") from None
    try:
        payload = json.loads(raw)
    except ValueError:
        raise TelegramError("Telegram devolvió una respuesta no válida.") from None
    if not isinstance(payload, dict) or payload.get("ok") is not True:
        raise TelegramError("Telegram no confirmó el envío del mensaje.")
