# ruff: noqa: F811 -- pytest fixtures shared from test_fulfillment are used as parameters
"""Log in with Telegram (app/telegram_login.py)."""

import re

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from app.accounts import COOKIE
from app.main import app, settings
from app.models import Customer
from app.telegram_login import handle_update
from tests.test_fulfillment import BUYER, checkout, client, engine  # noqa: F401 (fixtures)

ALIYA = {"id": 5551234, "first_name": "Aliya", "last_name": "Karimova", "username": "aliya_k", "language_code": "uz"}


@pytest.fixture(autouse=True)
def bot_settings():
    previous = settings.telegram_bot_token, settings.telegram_bot_username, settings.telegram_polling
    settings.telegram_bot_token, settings.telegram_bot_username, settings.telegram_polling = "123:test", "MegaPartsBot", False
    yield
    settings.telegram_bot_token, settings.telegram_bot_username, settings.telegram_polling = previous


class Bot:
    """Telegram, played by the test: messages to the bot, and what it answers."""

    def __init__(self, engine):
        self.engine = engine
        self.sent: list[tuple[int, str, dict | None]] = []

    def message(self, sender=ALIYA, **body):
        update = {"update_id": 1, "message": {"from": sender, "chat": {"id": sender["id"]}, **body}}
        with Session(self.engine) as session:
            handle_update(session, update, lambda chat, text, keyboard: self.sent.append((chat, text, keyboard)))
        return self.sent[-1]

    def code(self):
        return re.search(r"\b(\d{6})\b", self.sent[-1][1]).group(1)


def start(client):
    started = client.post("/api/v1/account/telegram/start", json={"session_id": BUYER})
    assert started.status_code == 200, started.text
    return started.json()


def test_the_button_shows_only_when_a_bot_is_set_up(client) -> None:
    assert client.get("/api/v1/account/session").json()["telegram_login"] is True
    settings.telegram_bot_token = ""
    assert client.get("/api/v1/account/session").json()["telegram_login"] is False
    assert client.post("/api/v1/account/telegram/start", json={}).status_code == 503


def test_a_first_telegram_login_makes_an_account_with_a_confirmed_phone(client, engine) -> None:
    number = checkout(client, "A").json()["order_number"]  # ordered before logging in
    login = start(client)
    assert login["bot_url"] == f"https://t.me/MegaPartsBot?start={login['token']}"
    bot = Bot(engine)
    # Not opened in the bot yet.
    early = client.post("/api/v1/account/telegram/verify", json={"token": login["token"], "code": "000000"})
    assert early.json()["detail"]["code"] == "tg_not_ready"
    _, text, keyboard = bot.message(text=f"/start {login['token']}")
    assert keyboard["keyboard"][0][0]["request_contact"] is True
    # Someone else's number is refused.
    _, text, _ = bot.message(contact={"phone_number": "998909999999", "user_id": 777})
    assert "o‘zingizning" in text
    bot.message(contact={"phone_number": "998901112233", "user_id": ALIYA["id"]})
    code = bot.code()
    wrong = client.post("/api/v1/account/telegram/verify", json={"token": login["token"], "code": "111111" if code != "111111" else "222222"})
    assert wrong.json()["detail"]["code"] == "code_wrong"
    done = client.post("/api/v1/account/telegram/verify", json={"token": login["token"], "code": code, "session_id": BUYER})
    assert done.status_code == 200, done.text
    account = done.json()
    assert (account["name"], account["phone"], account["phone_verified"]) == ("Aliya Karimova", "+998901112233", True)
    assert (account["telegram_username"], account["has_password"]) == ("aliya_k", False)
    assert client.cookies.get(COOKIE)
    # The order made before logging in is in the account.
    assert [order["number"] for order in client.get("/api/v1/orders", params={"session_id": "elsewhere-1"}).json()] == [number]
    # A used code does not work twice.
    again = client.post("/api/v1/account/telegram/verify", json={"token": login["token"], "code": code})
    assert again.json()["detail"]["code"] in ("code_expired", "tg_unknown")
    # No password yet: password login is refused, setting one needs no current password.
    assert client.post("/api/v1/account/login", json={"phone": "+998901112233", "password": "anything-at-all"}).status_code == 401
    assert client.post("/api/v1/account/password", json={"new": "aliya-parol-1"}).status_code == 204
    assert client.get("/api/v1/account").json()["has_password"] is True


def test_telegram_links_to_an_account_made_with_a_password_and_logs_in_next_time_at_once(client, engine) -> None:
    client.post("/api/v1/account/register", json={"phone": "+998 90 111 22 33", "name": "Aliya", "password": "aliya-parol-1"})
    client.post("/api/v1/account/logout")
    bot = Bot(engine)
    login = start(client)
    bot.message(text=f"/start {login['token']}")
    bot.message(contact={"phone_number": "+998901112233", "user_id": ALIYA["id"]})
    linked = client.post("/api/v1/account/telegram/verify", json={"token": login["token"], "code": bot.code()}).json()
    assert (linked["name"], linked["telegram_linked"], linked["has_password"]) == ("Aliya", True, True)
    with Session(engine) as session:
        assert session.scalar(select(Customer).where(Customer.phone == "+998901112233")).phone_verified is True
        assert len(session.scalars(select(Customer)).all()) == 1  # linked, not a second account
    # On another device: Start sends the code straight away, no phone needed.
    with TestClient(app) as phone:
        login = start(phone)
        _, _text, keyboard = bot.message(text=f"/start {login['token']}")
        assert keyboard == {"remove_keyboard": True}
        assert phone.post("/api/v1/account/telegram/verify", json={"token": login["token"], "code": bot.code()}).status_code == 200


def test_a_login_link_sent_by_someone_else_cannot_log_them_in(client, engine) -> None:
    bot = Bot(engine)
    login = start(client)  # the attacker's browser
    bot.message(text=f"/start {login['token']}")
    bot.message(contact={"phone_number": "998901112233", "user_id": ALIYA["id"]})
    # The code went to Aliya's Telegram only; guessing fails, and five wrong guesses end it.
    for _ in range(5):
        client.post("/api/v1/account/telegram/verify", json={"token": login["token"], "code": "000001"})
    final = client.post("/api/v1/account/telegram/verify", json={"token": login["token"], "code": bot.code()})
    assert final.json()["detail"]["code"] == "code_expired"
    # Another browser cannot finish a login it did not start, even with the code. (Aliya's
    # Telegram is linked now, so Start alone brings the code.)
    login = start(client)
    bot.message(text=f"/start {login['token']}")
    with TestClient(app) as other:
        stolen = other.post("/api/v1/account/telegram/verify", json={"token": login["token"], "code": bot.code()})
        assert stolen.json()["detail"]["code"] == "tg_unknown"
    # A second Telegram account cannot take over a started login.
    _, text, _ = bot.message(sender={**ALIYA, "id": 999}, text=f"/start {login['token']}")
    assert "boshqa Telegram" in text


def test_the_bot_answers_strangers_and_old_links_politely(engine) -> None:
    bot = Bot(engine)
    assert "saytda" in bot.message(text="salom")[1].lower()
    assert "eskirgan" in bot.message(text="/start not-a-real-login")[1]
    russian = {**ALIYA, "language_code": "ru"}
    assert "устарела" in bot.message(sender=russian, text="/start not-a-real-login")[1]
