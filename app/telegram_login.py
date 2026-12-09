"""Log in with Telegram, through the site's bot.

1. The buyer presses "Log in with Telegram". The site makes a one-time login (10 minutes)
   and shows a link to the bot: t.me/<bot>?start=<login>.
2. In Telegram they press Start. The first time, the bot asks them to share their phone
   number with Telegram's own button: Telegram vouches the number is theirs, so the account's
   phone is confirmed. A phone that already has an account (signed up with a password) gets
   Telegram linked to it; otherwise an account is made with their Telegram name.
3. The bot sends a 6-digit code; they type it on the site, which logs them in.

The code typed back is what makes it safe: a login link someone else sent cannot log that
person in, because only the Telegram account that pressed Start receives the code. Codes are
stored hashed; five wrong codes end the login.

Set TELEGRAM_BOT_TOKEN and TELEGRAM_BOT_USERNAME in .env (the bot from @BotFather). The
server then reads the bot's messages itself (long polling), so it works on any address,
the demo's changing links included. Without the token the button is hidden.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts import (
    AccountOut,
    SessionDep,
    _refuse,
    _set_cookie,
    account_out,
    claim_browser,
    normalize_phone,
)
from app.config import get_settings
from app.models import Customer, TelegramLogin
from app.tg_app import app_button, language_of
from app.tg_webapp import public_url

settings = get_settings()
log = logging.getLogger("megaparts.telegram")
LOGIN_MINUTES = 10
MAX_ATTEMPTS = 5
BROWSER_COOKIE = "megaparts_tg_login"

TEXT = {
    "uz": {
        "expired": "Bu kirish havolasi eskirgan yoki ishlatilgan. Saytda «Telegram orqali kirish»ni qayta bosing.",
        "other": "Bu kirish havolasi boshqa Telegram akkaunti uchun ochilgan. Saytda qaytadan boshlang.",
        "share": "MegaParts’ga kirish uchun telefon raqamingizni yuboring (pastdagi tugma). Telegram raqam sizniki ekanini tasdiqlaydi.",
        "share_button": "📱 Telefon raqamni yuborish",
        "own_only": "Faqat o‘zingizning raqamingizni pastdagi tugma bilan yuboring.",
        "taken": "Bu raqam boshqa Telegram akkauntiga ulangan. MegaParts bilan bog‘laning.",
        "bad_phone": "Bu raqamni o‘qib bo‘lmadi. MegaParts bilan bog‘laning.",
        "start_on_site": "Kirish uchun saytda «Telegram orqali kirish» tugmasini bosing.",
        "code": "MegaParts’ga kirish kodi: {code}\n\nUni saytdagi oynaga yozing. Kod 10 daqiqa amal qiladi.\n⚠️ Kodni hech kimga bermang: MegaParts xodimlari uni so‘ramaydi.",
        "welcome": "Assalomu alaykum! Bu MegaParts — avtoehtiyot qismlar bozori.\n\nKabinetda buyurtmalaringiz holati, sotuvchilar manzili va telefoni, mashinalaringiz va manzillaringiz. Buyurtma o‘zgarsa, shu yerga xabar keladi.",
        "open_app": "🧰 Kabinetni ochish",
        "linked": "Tayyor, {name}! Telefon raqamingiz tasdiqlandi va Telegram MegaParts akkauntingizga ulandi.",
        "menu": "Kabinet",
    },
    "ru": {
        "expired": "Ссылка для входа устарела или уже использована. Нажмите «Войти через Telegram» на сайте ещё раз.",
        "other": "Эта ссылка открыта для другого аккаунта Telegram. Начните заново на сайте.",
        "share": "Чтобы войти в MegaParts, отправьте свой номер телефона (кнопка ниже). Telegram подтвердит, что номер ваш.",
        "share_button": "📱 Отправить номер телефона",
        "own_only": "Отправьте, пожалуйста, свой номер кнопкой ниже.",
        "taken": "Этот номер привязан к другому аккаунту Telegram. Свяжитесь с MegaParts.",
        "bad_phone": "Не удалось прочитать номер. Свяжитесь с MegaParts.",
        "start_on_site": "Чтобы войти, нажмите на сайте «Войти через Telegram».",
        "code": "Код для входа в MegaParts: {code}\n\nВведите его на сайте. Код действует 10 минут.\n⚠️ Никому не сообщайте код: сотрудники MegaParts его не спрашивают.",
        "welcome": "Здравствуйте! Это MegaParts — маркетплейс автозапчастей.\n\nВ кабинете: статус заказов, адреса и телефоны продавцов, ваши машины и адреса. Когда заказ меняется, сообщение придёт сюда.",
        "open_app": "🧰 Открыть кабинет",
        "linked": "Готово, {name}! Номер подтверждён, Telegram привязан к вашему аккаунту MegaParts.",
        "menu": "Кабинет",
    },
}


def _text(language: str | None, key: str, **values) -> str:
    return TEXT["ru" if (language or "").startswith("ru") else "uz"][key].format(**values)


def _hash(token: str, code: str) -> str:
    return hashlib.sha256(f"{token}:{code}".encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(UTC)


def _expired(login: TelegramLogin) -> bool:
    expires = login.expires_at if login.expires_at.tzinfo else login.expires_at.replace(tzinfo=UTC)
    return expires < _now()


# ---------- The bot's side ----------

Send = Callable[[int, str, dict | None], None]


def _send_code(session: Session, login: TelegramLogin, customer: Customer, chat_id: int,
               language: str | None, send: Send) -> None:
    code = f"{secrets.randbelow(10**6):06d}"
    login.customer_id = customer.id
    login.code_hash = _hash(login.token, code)
    login.status = "CODE_SENT"
    login.expires_at = _now() + timedelta(minutes=LOGIN_MINUTES)
    session.commit()
    send(chat_id, _text(language, "code", code=code), {"remove_keyboard": True})


def _welcome(chat_id: int, language: str | None, send: Send) -> None:
    """/start or any message: what the bot is for, with the button that opens the cabinet."""
    keyboard = app_button(_text(language, "open_app"))
    if keyboard is None:  # the site has no https address yet: the old way in
        send(chat_id, _text(language, "start_on_site"), None)
        return
    send(chat_id, _text(language, "welcome"), keyboard)


def handle_update(session: Session, update: dict, send: Send) -> None:
    """One message to the bot: /start with a login, or the shared phone number."""
    message = update.get("message") or {}
    sender = message.get("from") or {}
    chat_id = (message.get("chat") or {}).get("id")
    if not sender.get("id") or chat_id is None or sender.get("is_bot"):
        return
    telegram_id, language = int(sender["id"]), sender.get("language_code")
    text = (message.get("text") or "").strip()

    if text.startswith("/start"):
        token = text.removeprefix("/start").strip()[:64]
        login = session.get(TelegramLogin, token) if token else None
        if not token:
            _welcome(chat_id, language, send)
            return
        if login is None or login.status not in ("PENDING", "CODE_SENT") or _expired(login):
            send(chat_id, _text(language, "expired"), None)
            return
        if login.telegram_id is not None and login.telegram_id != telegram_id:
            send(chat_id, _text(language, "other"), None)
            return
        login.telegram_id = telegram_id
        session.commit()
        customer = session.scalar(select(Customer).where(Customer.telegram_id == telegram_id))
        if customer is not None:
            customer.telegram_username = sender.get("username") or customer.telegram_username
            _send_code(session, login, customer, chat_id, language, send)
            return
        keyboard = {"keyboard": [[{"text": _text(language, "share_button"), "request_contact": True}]],
                    "resize_keyboard": True, "one_time_keyboard": True}
        send(chat_id, _text(language, "share"), keyboard)
        return

    contact = message.get("contact")
    if contact:
        # Telegram marks a contact the sender shared about themselves with their own id.
        if contact.get("user_id") != telegram_id:
            send(chat_id, _text(language, "own_only"), None)
            return
        login = session.scalar(
            select(TelegramLogin).where(TelegramLogin.telegram_id == telegram_id,
                                        TelegramLogin.status == "PENDING")
            .order_by(TelegramLogin.created_at.desc()))
        if login is not None and _expired(login):
            login = None
        raw = str(contact.get("phone_number") or "")
        phone = normalize_phone(raw if raw.startswith("+") else f"+{raw}")
        if phone is None:
            send(chat_id, _text(language, "bad_phone"), {"remove_keyboard": True})
            return
        customer = session.scalar(select(Customer).where(Customer.phone == phone))
        if customer is not None and customer.telegram_id not in (None, telegram_id):
            send(chat_id, _text(language, "taken"), {"remove_keyboard": True})
            return
        if customer is None:
            name = " ".join(filter(None, [sender.get("first_name"), sender.get("last_name")])).strip()
            customer = Customer(phone=phone, name=(name or phone)[:200], password_hash=None,
                                session_version=1, garage=[], favourite_sellers=[], created_at=_now())
            session.add(customer)
        customer.telegram_id = telegram_id
        customer.telegram_username = sender.get("username")
        customer.phone_verified = True  # Telegram vouches the number is theirs
        session.flush()
        if login is not None:
            _send_code(session, login, customer, chat_id, language, send)
            return
        # No site login waiting: the phone was shared to open the cabinet (app/tg_app.py).
        if customer.language is None:
            customer.language = language_of(language)
        session.commit()
        keyboard = app_button(_text(language, "open_app"))
        if keyboard is None:
            keyboard = {"remove_keyboard": True}
        send(chat_id, _text(language, "linked", name=customer.name), keyboard)
        return

    _welcome(chat_id, language, send)


# ---------- The site's side ----------

router = APIRouter(prefix=f"{settings.api_prefix}/account/telegram", tags=["Customer accounts"])


class StartIn(BaseModel):
    session_id: str | None = Field(default=None, max_length=100)


class StartOut(BaseModel):
    token: str
    bot_url: str
    minutes: int = LOGIN_MINUTES


@router.post("/start", response_model=StartOut)
def start_login(payload: StartIn, response: Response, session: SessionDep) -> StartOut:
    if not (settings.telegram_bot_token and settings.telegram_bot_username):
        raise _refuse(503, "telegram_off", "Telegram login is not set up")
    token = secrets.token_urlsafe(24)
    session.add(TelegramLogin(token=token, session_id=payload.session_id, status="PENDING",
                              created_at=_now(), expires_at=_now() + timedelta(minutes=LOGIN_MINUTES)))
    session.commit()
    # Only the browser that started it can finish it.
    response.set_cookie(BROWSER_COOKIE, token, max_age=LOGIN_MINUTES * 60 + 300, httponly=True,
                        samesite="lax", secure=settings.secure_cookies, path="/")
    return StartOut(token=token, bot_url=f"https://t.me/{settings.telegram_bot_username.lstrip('@')}?start={token}")


class VerifyIn(BaseModel):
    token: str = Field(max_length=64)
    code: str = Field(max_length=12)
    session_id: str | None = Field(default=None, max_length=100)


@router.post("/verify", response_model=AccountOut)
def verify_login(payload: VerifyIn, request: Request, response: Response, session: SessionDep) -> AccountOut:
    login = session.get(TelegramLogin, payload.token)
    browser = request.cookies.get(BROWSER_COOKIE, "")
    if login is None or not hmac.compare_digest(browser, payload.token):
        raise _refuse(404, "tg_unknown", "Start again with the Telegram button")
    if login.status == "PENDING":
        raise _refuse(409, "tg_not_ready", "Open the bot and press Start first")
    if login.status != "CODE_SENT" or _expired(login):
        raise _refuse(410, "code_expired", "The code has expired; start again")
    code = "".join(char for char in payload.code if char.isdigit())
    if not hmac.compare_digest(login.code_hash or "", _hash(login.token, code)):
        login.attempts += 1
        if login.attempts >= MAX_ATTEMPTS:
            login.status = "FAILED"
        session.commit()
        raise _refuse(401, "code_wrong" if login.status != "FAILED" else "code_expired", "Wrong code")
    login.status = "USED"
    customer = session.get(Customer, login.customer_id)
    customer.last_login_at = _now()
    claim_browser(session, customer, payload.session_id or login.session_id)
    session.commit()
    _set_cookie(response, customer)
    response.delete_cookie(BROWSER_COOKIE, path="/")
    return account_out(session, customer)


# ---------- Listening to the bot ----------


def _call(method: str, payload: dict, timeout: float = 35) -> dict:
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{settings.telegram_bot_token}/{method}",
        data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        return json.loads(answer.read())


def _send(chat_id: int, text: str, keyboard: dict | None) -> None:
    payload = {"chat_id": chat_id, "text": text}
    if keyboard is not None:
        payload["reply_markup"] = keyboard
    try:
        _call("sendMessage", payload, timeout=15)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        log.warning("Telegram sendMessage failed: %s", error)


def set_menu_button() -> None:
    """The button beside the chat's text box opens the cabinet (/tg). Without an https
    address it goes back to Telegram's default, so no old demo link stays on it."""
    base = public_url()
    button = ({"type": "web_app", "text": _text("uz", "menu"), "web_app": {"url": f"{base}/tg"}}
              if base else {"type": "default"})
    try:
        _call("setChatMenuButton", {"menu_button": button}, timeout=15)
        _call("setMyCommands", {"commands": [{"command": "start", "description": "MegaParts kabineti"}]}, timeout=15)
        _call("setMyCommands", {"commands": [{"command": "start", "description": "Кабинет MegaParts"}],
                                "language_code": "ru"}, timeout=15)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        log.warning("Telegram menu button not set: %s", error)


class BotListener:
    """Reads the bot's messages with long polling, in a background thread."""

    def __init__(self, session_factory):
        self.session_factory = session_factory
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, name="telegram-bot", daemon=True)

    def run(self) -> None:
        offset, pause = None, 1
        try:  # a bot that had a webhook must drop it for polling to work
            _call("deleteWebhook", {}, timeout=15)
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            log.warning("Telegram deleteWebhook failed: %s", error)
        set_menu_button()
        while not self.stop.is_set():
            try:
                answer = _call("getUpdates", {"timeout": 25, "offset": offset,
                                              "allowed_updates": ["message"]})
                pause = 1
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
                log.warning("Telegram getUpdates failed: %s", error)
                self.stop.wait(pause)
                pause = min(pause * 2, 60)
                continue
            for update in answer.get("result", []):
                offset = update["update_id"] + 1
                try:
                    with self.session_factory() as session:
                        handle_update(session, update, _send)
                except Exception:  # one bad message must not stop the bot
                    log.exception("Telegram update %s failed", update.get("update_id"))
            time.sleep(0.2)


def start_listener(session_factory) -> BotListener | None:
    if not (settings.telegram_bot_token and settings.telegram_polling):
        return None
    listener = BotListener(session_factory)
    listener.thread.start()
    return listener
