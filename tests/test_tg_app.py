# ruff: noqa: F811 -- pytest fixtures shared from test_fulfillment are used as parameters
"""The buyer's cabinet inside Telegram (app/tg_app.py, app/tg_webapp.py)."""

import json
import time

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from app import telegram_login
from app.accounts import COOKIE
from app.main import app, settings
from app.models import Customer
from app.tg_webapp import sign, telegram_user
from tests.test_fulfillment import BUYER, checkout, client, engine, order, seller_login  # noqa: F401 (fixtures)
from tests.test_telegram_login import ALIYA, Bot

TOKEN = "123:test"
SITE = "https://megaparts.example"


@pytest.fixture
def bot(no_telegram, monkeypatch):
    """A bot is set up and the site has an https address; bot messages land in the list."""
    monkeypatch.setattr(settings, "telegram_bot_token", TOKEN)
    monkeypatch.setattr(settings, "telegram_bot_username", "MegaPartsBot")
    monkeypatch.setattr(settings, "public_url", SITE)
    return no_telegram


def init_data(user=ALIYA, signed_at=None, token=TOKEN):
    return sign({"query_id": "AAHdF6IQAAAAAN0XohDhrOrc", "user": json.dumps(user),
                 "auth_date": str(int(signed_at or time.time()))}, token)


def as_telegram(user=ALIYA):
    return {"X-Telegram-Init-Data": init_data(user)}


def test_only_data_telegram_signed_with_our_bot_is_believed(monkeypatch) -> None:
    monkeypatch.setattr(settings, "telegram_bot_token", TOKEN)
    good = init_data()
    assert telegram_user(good)["id"] == ALIYA["id"]
    # Another bot's signature, a changed user, an old one, nothing at all.
    assert telegram_user(init_data(token="999:other")) is None
    assert telegram_user(good.replace("Aliya", "Bobur")) is None
    assert telegram_user(init_data(signed_at=time.time() - 2 * 86400)) is None
    assert telegram_user("") is None and telegram_user("hash=abc") is None
    # No bot set up: nobody is believed.
    monkeypatch.setattr(settings, "telegram_bot_token", "")
    assert telegram_user(good) is None


def test_sharing_the_phone_in_the_bot_opens_the_cabinet(client, engine, bot) -> None:
    assert client.get("/tg").status_code == 200
    assert client.get("/api/v1/tg/me").json()["detail"]["code"] == "tg_required"
    first = client.get("/api/v1/tg/me", headers=as_telegram()).json()
    assert first["linked"] is False and first["telegram"]["first_name"] == "Aliya" and first["account"] is None
    # The app asks Telegram for the phone; Telegram sends it to the bot as a contact.
    _, text, keyboard = Bot(engine).message(contact={"phone_number": "998901112233", "user_id": ALIYA["id"]})
    assert "Tayyor, Aliya Karimova" in text
    assert keyboard["inline_keyboard"][0][0]["web_app"] == {"url": f"{SITE}/tg"}
    with TestClient(app) as telegram:
        me = telegram.get("/api/v1/tg/me", headers=as_telegram())
        body = me.json()
        assert body["linked"] is True and body["account"]["phone"] == "+998901112233"
        assert body["account"]["phone_verified"] is True and body["language"] == "uz"
        # Links from the app to the site, in the same Telegram window, are signed in too.
        assert telegram.cookies.get(COOKIE)
    # Someone else's Telegram does not see it.
    stranger = {**ALIYA, "id": 42, "first_name": "Bobur"}
    assert client.get("/api/v1/tg/me", headers=as_telegram(stranger)).json()["linked"] is False


def test_a_site_account_with_that_phone_is_linked_not_copied(client, engine, bot) -> None:
    client.post("/api/v1/account/register", json={"phone": "+998 90 111 22 33", "name": "Aliya", "password": "aliya-parol-1"})
    number = checkout(client, "A").json()["order_number"]
    client.post("/api/v1/account/logout")
    Bot(engine).message(contact={"phone_number": "+998901112233", "user_id": ALIYA["id"]})
    with Session(engine) as session:
        assert len(session.scalars(select(Customer)).all()) == 1
    # In Telegram, with no cookie at all, the site's own endpoints answer for Aliya.
    with TestClient(app) as telegram:
        headers = as_telegram()
        orders = telegram.get("/api/v1/orders", params={"session_id": "tg-somewhere-else"}, headers=headers).json()
        assert [entry["number"] for entry in orders] == [number]
        detail = telegram.get(f"/api/v1/orders/{number}", params={"session_id": "tg-somewhere-else"}, headers=headers)
        assert detail.status_code == 200 and detail.json()["groups"][0]["supplier_name"] == "Seller A"
        assert telegram.get("/api/v1/account", headers=headers).json()["name"] == "Aliya"
        # A forged header is nobody, even beside a valid cookie.
        telegram.get("/api/v1/tg/me", headers=headers)
        assert telegram.get("/api/v1/account", headers={"X-Telegram-Init-Data": "user=%7B%7D&hash=0"}).status_code == 401


def test_order_news_reaches_the_bot_after_it_is_saved(client, engine, bot) -> None:
    client.post("/api/v1/account/register", json={"phone": "+998 90 111 22 33", "name": "Aliya", "password": "aliya-parol-1"})
    Bot(engine).message(contact={"phone_number": "+998901112233", "user_id": ALIYA["id"]})
    bot.clear()
    number = checkout(client, "AB").json()["order_number"]
    chat, text, keyboard = bot[-1]
    assert chat == ALIYA["id"] and f"Buyurtma {number} qabul qilindi" in text and "Seller A, Seller B" in text
    assert keyboard["inline_keyboard"][0][0]["web_app"]["url"] == f"{SITE}/tg?order={number}"
    groups = {group["supplier_name"]: group["id"] for group in order(client, number)["groups"]}
    seller_login(client, "A")
    client.post(f"/api/v1/seller-portal/groups/{groups['Seller A']}/status", json={"status": "READY_FOR_PICKUP"})
    _, text, _ = bot[-1]
    assert number in text and "Seller A: Olib ketishga tayyor" in text and "manzil" in text
    # In Russian when the buyer chose Russian, and nothing once they switch the news off.
    with TestClient(app) as telegram:
        assert telegram.patch("/api/v1/tg/settings", json={"language": "ru"}, headers=as_telegram()).json() == {"notify": True, "language": "ru"}
        client.post(f"/api/v1/seller-portal/groups/{groups['Seller A']}/status", json={"status": "COLLECTED"})
        assert "Seller A: Получено" in bot[-1][1] and "Спасибо" in bot[-1][1]
        telegram.patch("/api/v1/tg/settings", json={"notify": False}, headers=as_telegram())
    count = len(bot)
    seller_login(client, "B")
    client.post(f"/api/v1/seller-portal/groups/{groups['Seller B']}/status", json={"status": "READY_FOR_PICKUP"})
    assert len(bot) == count
    # The site's own notice is still there.
    assert client.get("/api/v1/notifications", params={"session_id": BUYER}).json()[0]["status"] == "READY_FOR_PICKUP"


def test_a_change_that_is_not_saved_sends_nothing(engine, bot) -> None:
    from app.tg_app import OUTBOX

    with Session(engine) as session:
        session.scalars(select(Customer)).all()  # a change in progress, as in set_status
        session.info[OUTBOX] = [(1, "never", None)]
        session.rollback()
        assert OUTBOX not in session.info
    assert bot == []


def test_the_bot_greets_with_the_cabinet_button(engine, bot, monkeypatch) -> None:
    _, text, keyboard = Bot(engine).message(text="/start")
    assert "MegaParts" in text and keyboard["inline_keyboard"][0][0]["web_app"]["url"] == f"{SITE}/tg"
    _, text, _ = Bot(engine).message(sender={**ALIYA, "language_code": "ru"}, text="привет")
    assert "Здравствуйте" in text
    # Without an https address the bot cannot open the app: the old answer.
    monkeypatch.setattr(settings, "public_url", "http://localhost:8000")
    assert "saytda" in Bot(engine).message(text="/start")[1].lower()


def test_an_old_telegram_asks_for_the_phone_in_the_chat(client, bot, monkeypatch) -> None:
    sent = []
    monkeypatch.setattr(telegram_login, "_send", lambda chat, text, keyboard: sent.append((chat, text, keyboard)))
    assert client.post("/api/v1/tg/ask-contact").status_code == 401
    assert client.post("/api/v1/tg/ask-contact", headers=as_telegram()).status_code == 204
    chat, _, keyboard = sent[0]
    assert chat == ALIYA["id"] and keyboard["keyboard"][0][0]["request_contact"] is True


def test_the_menu_button_opens_the_cabinet(bot, monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(telegram_login, "_call", lambda method, payload, timeout=35: calls.append((method, payload)) or {})
    telegram_login.set_menu_button()
    assert calls[0] == ("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Kabinet", "web_app": {"url": f"{SITE}/tg"}}})
    calls.clear()
    monkeypatch.setattr(settings, "public_url", "")
    telegram_login.set_menu_button()
    assert calls[0] == ("setChatMenuButton", {"menu_button": {"type": "default"}})
