"""Who opened the Telegram app: Telegram's signed `initData`, checked on the server.

Telegram hands the Mini App a query string (user, auth_date, hash, ...) signed with a key
made from the bot's token, as its documentation describes
(core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app):

    secret = HMAC_SHA256(key="WebAppData", message=bot_token)
    hash   = hex(HMAC_SHA256(key=secret, message=data_check_string))

where data_check_string is every other field as "key=value", sorted, joined by newlines.
The page sends it back in the X-Telegram-Init-Data header; only the server, which holds the
token, can tell it is genuine. It is kept for a day, as an open app may sit for hours.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from urllib.parse import parse_qsl

from app.config import get_settings

HEADER = "x-telegram-init-data"
MAX_AGE = 24 * 3600


def telegram_user(init_data: str | None, bot_token: str | None = None, now: float | None = None) -> dict | None:
    """The Telegram user the data was signed for, or None when it is missing, forged or old."""
    token = get_settings().telegram_bot_token if bot_token is None else bot_token
    if not init_data or not token or len(init_data) > 4096:
        return None
    try:
        fields = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=True))
    except ValueError:
        return None
    received = fields.pop("hash", "")
    check = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not received or not hmac.compare_digest(expected, received):
        return None
    try:
        signed_at = int(fields.get("auth_date", "0"))
        user = json.loads(fields.get("user", "null"))
    except ValueError:
        return None
    if not isinstance(user, dict) or not isinstance(user.get("id"), int):
        return None
    if (now or time.time()) - signed_at > MAX_AGE:
        return None
    return user


def sign(fields: dict, bot_token: str) -> str:
    """initData as Telegram would make it: for tests and the local preview only."""
    from urllib.parse import urlencode

    check = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    return urlencode({**fields, "hash": hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()})


def public_url() -> str:
    """The site's https address, for the bot's buttons that open the app. PUBLIC_URL in .env
    (start-demo.ps1 sets it to the tunnel's link); on Render its own address. Telegram opens
    apps over https only, so anything else counts as none."""
    url = (get_settings().public_url or os.environ.get("RENDER_EXTERNAL_URL", "")).strip().rstrip("/")
    return url if url.startswith("https://") else ""
