"""SMS: the one-time codes buyers sign in with (app/sms_login.py).

SMS_PROVIDER in .env chooses the sender:

- "" (empty): no SMS. The site signs in with phone and password (and Telegram).
- "log": test mode. Nothing is sent: each code is written to the server log and listed in
  Admin -> Customers, so the whole sign-in can be tried before the SMS service is ready.
  Password login stays on, as real buyers cannot get a code yet.
- "eskiz": real SMS through Eskiz.uz (https://notify.eskiz.uz, the company's own account).
  ESKIZ_EMAIL and ESKIZ_PASSWORD are the cabinet's login; ESKIZ_FROM the sender name Eskiz
  gave (4546 until a name of our own is registered). SMS_CODE_TEXT must be the template text
  exactly as Eskiz approved it. With real SMS, buyers sign in with a code only.

The Eskiz calls follow Eskiz's own API description (documenter.getpostman.com/view/663428/RzfmES4z):
POST /api/auth/login (email, password) -> data.token, a bearer token for about a month;
POST /api/message/sms/send (mobile_phone 998XXXXXXXXX, message, from). A refused token is
renewed once by logging in again.
"""

from __future__ import annotations

import json
import logging
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from datetime import UTC, datetime
from typing import ClassVar

from app.config import get_settings

log = logging.getLogger("megaparts.sms")


class SmsNotConfigured(RuntimeError):
    pass


class SmsFailed(RuntimeError):
    pass


class SmsSender:
    name = "none"
    real = False

    def send(self, phone: str, text: str) -> None:
        raise SmsNotConfigured("No SMS service is connected (SMS_PROVIDER in .env)")


class LogSender(SmsSender):
    """Test mode: the message goes to the log and the staff list, not to a phone."""

    name = "log"
    sent: ClassVar[deque] = deque(maxlen=50)

    def send(self, phone: str, text: str) -> None:
        self.sent.appendleft({"phone": phone, "text": text, "at": datetime.now(UTC)})
        log.warning("TEST SMS (not sent) to %s: %s", phone, text)


class EskizSender(SmsSender):
    name = "eskiz"
    real = True
    _token: str | None = None
    _lock = threading.Lock()

    def __init__(self, base_url: str, email: str, password: str, sender: str, timeout: float = 15) -> None:
        self.base_url, self.email, self.password, self.sender, self.timeout = base_url.rstrip("/"), email, password, sender, timeout

    def _post(self, path: str, fields: dict, token: str | None = None) -> tuple[int, dict]:
        request = urllib.request.Request(f"{self.base_url}{path}", data=urllib.parse.urlencode(fields).encode(), method="POST")
        request.add_header("Content-Type", "application/x-www-form-urlencoded")
        request.add_header("Accept", "application/json")
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return response.status, json.loads(response.read() or b"{}")
        except urllib.error.HTTPError as error:
            try:
                body = json.loads(error.read() or b"{}")
            except ValueError:
                body = {}
            return error.code, body
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            raise SmsFailed(f"Eskiz did not answer: {error}") from error

    def _login(self) -> str:
        status, body = self._post("/api/auth/login", {"email": self.email, "password": self.password})
        token = (body.get("data") or {}).get("token") if isinstance(body, dict) else None
        if status != 200 or not token:
            raise SmsFailed(f"Eskiz login refused ({status}): {body.get('message') if isinstance(body, dict) else ''}")
        EskizSender._token = token
        return token

    def send(self, phone: str, text: str) -> None:
        fields = {"mobile_phone": phone.lstrip("+"), "message": text, "from": self.sender}
        with self._lock:
            token = EskizSender._token or self._login()
        status, body = self._post("/api/message/sms/send", fields, token)
        if status == 401:  # the month-long token ran out
            with self._lock:
                token = self._login()
            status, body = self._post("/api/message/sms/send", fields, token)
        if status not in (200, 201):
            raise SmsFailed(f"Eskiz refused the SMS ({status}): {body.get('message') if isinstance(body, dict) else ''}")
        log.info("SMS to %s accepted by Eskiz: %s", phone[:-4] + "****", body.get("id") if isinstance(body, dict) else "")


def get_sender() -> SmsSender:
    settings = get_settings()
    provider = settings.sms_provider.strip().lower()
    if provider == "log":
        return LogSender()
    if provider == "eskiz" and settings.eskiz_email and settings.eskiz_password:
        return EskizSender(settings.eskiz_url, settings.eskiz_email, settings.eskiz_password, settings.eskiz_from)
    return SmsSender()


def sms_login_on() -> bool:
    return get_sender().name != "none"


def real_sms() -> bool:
    """Real codes reach phones: then passwords are no longer a way in."""
    return get_sender().real
