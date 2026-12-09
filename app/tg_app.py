"""The buyer's cabinet inside Telegram: a Mini App at /tg, opened from the bot's menu button.

- Who opens it is Telegram's signed data (app/tg_webapp.py), sent with every request; the
  site's own endpoints (orders, account, addresses) then answer for the buyer whose
  Telegram it is (app/accounts.py `current_customer`). Nothing new to log in with.
- A Telegram with no account yet shares its phone number with Telegram's own button; the
  bot links it to the account with that phone, or makes one (app/telegram_login.py).
- Order news goes to the bot too: every change a seller, MegaParts or the courier service
  makes, and a new order. Buyers can switch it off in the app. Messages are sent only
  after the change is saved, in the background, so a slow Telegram never holds up a seller.

PUBLIC_URL (app/tg_webapp.py `public_url`) is the address the bot's buttons open; without
it the bot still writes, just without the buttons.
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.accounts import (
    AccountOut,
    CustomerDep,
    SessionDep,
    SignedIn,
    _refuse,
    _set_cookie,
    account_out,
)
from app.config import get_settings
from app.models import Customer, CustomerOrder, FulfillmentGroup, Supplier
from app.tg_webapp import HEADER, public_url, telegram_user

settings = get_settings()
log = logging.getLogger("megaparts.telegram")
LANGUAGES = ("uz", "ru", "en")
OUTBOX = "telegram_outbox"


def language_of(code: str | None) -> str:
    code = (code or "").lower()
    return "ru" if code.startswith("ru") else "en" if code.startswith("en") else "uz"


# ---------- What the bot writes about orders ----------

STATUS = {
    "uz": {
        "PREPARING": "Tayyorlanmoqda", "READY_FOR_PICKUP": "Olib ketishga tayyor", "COLLECTED": "Olib ketildi",
        "PICKUP_DELAYED": "Kechikmoqda", "CANCELLED": "Bekor qilindi", "ORDER_PLACED": "Qabul qilindi",
        "PROCESSING": "Ko‘rib chiqilmoqda", "PREPARING_SHIPMENT": "Jo‘natishga tayyorlanmoqda",
        "READY_FOR_COURIER": "Kuryerni kutmoqda", "PICKED_UP": "Kuryer oldi", "IN_TRANSIT": "Yo‘lda",
        "ARRIVING": "Tez orada yetib keladi", "DELIVERED": "Yetkazildi", "DELIVERY_FAILED": "Yetkazib bo‘lmadi",
    },
    "ru": {
        "PREPARING": "Готовится", "READY_FOR_PICKUP": "Можно забирать", "COLLECTED": "Получено",
        "PICKUP_DELAYED": "Задерживается", "CANCELLED": "Отменено", "ORDER_PLACED": "Принят",
        "PROCESSING": "В обработке", "PREPARING_SHIPMENT": "Готовится к отправке",
        "READY_FOR_COURIER": "Ждёт курьера", "PICKED_UP": "У курьера", "IN_TRANSIT": "В пути",
        "ARRIVING": "Скоро прибудет", "DELIVERED": "Доставлено", "DELIVERY_FAILED": "Не удалось доставить",
    },
    "en": {
        "PREPARING": "Preparing", "READY_FOR_PICKUP": "Ready to collect", "COLLECTED": "Collected",
        "PICKUP_DELAYED": "Delayed", "CANCELLED": "Cancelled", "ORDER_PLACED": "Received",
        "PROCESSING": "Processing", "PREPARING_SHIPMENT": "Preparing to ship",
        "READY_FOR_COURIER": "Waiting for the courier", "PICKED_UP": "With the courier", "IN_TRANSIT": "On the way",
        "ARRIVING": "Arriving soon", "DELIVERED": "Delivered", "DELIVERY_FAILED": "Could not deliver",
    },
}

WORDS = {
    "uz": {
        "order": "Buyurtma {number}", "placed": "✅ Buyurtma {number} qabul qilindi",
        "sellers": "Sotuvchilar: {names}", "follow": "Holatini shu yerda kuzatib borasiz.",
        "open": "Buyurtmani ochish",
        "READY_FOR_PICKUP": "Olib ketishingiz mumkin: manzil va ish vaqti ilovada.",
        "ARRIVING": "Kuryer tez orada yetib keladi.",
        "PICKUP_DELAYED": "Sotuvchi kechikmoqda. Batafsil ilovada.",
        "DELIVERY_FAILED": "Kuryer yetkaza olmadi. Ilovada manzil yoki kunni o‘zgartiring.",
        "DONE": "Rahmat, MegaParts’ni tanlaganingiz uchun!",
    },
    "ru": {
        "order": "Заказ {number}", "placed": "✅ Заказ {number} принят",
        "sellers": "Продавцы: {names}", "follow": "Статус будет приходить сюда.",
        "open": "Открыть заказ",
        "READY_FOR_PICKUP": "Можно забирать: адрес и часы работы в приложении.",
        "ARRIVING": "Курьер скоро будет у вас.",
        "PICKUP_DELAYED": "Продавец задерживается. Подробнее в приложении.",
        "DELIVERY_FAILED": "Курьер не смог доставить. Поменяйте адрес или день в приложении.",
        "DONE": "Спасибо, что выбрали MegaParts!",
    },
    "en": {
        "order": "Order {number}", "placed": "✅ Order {number} received",
        "sellers": "Sellers: {names}", "follow": "Its status will come here.",
        "open": "Open the order",
        "READY_FOR_PICKUP": "Ready to collect: the address and opening hours are in the app.",
        "ARRIVING": "The courier will be with you soon.",
        "PICKUP_DELAYED": "The seller is running late. Details in the app.",
        "DELIVERY_FAILED": "The courier could not deliver. Change the address or day in the app.",
        "DONE": "Thank you for choosing MegaParts!",
    },
}


def app_button(text: str, path: str = "/tg") -> dict | None:
    """An inline button that opens the Telegram app, when the site has an https address."""
    base = public_url()
    if not base:
        return None
    return {"inline_keyboard": [[{"text": text, "web_app": {"url": f"{base}{path}"}}]]}


def status_message(language: str, number: str, seller: str, status: str) -> str:
    words = WORDS[language]
    lines = [f"📦 {words['order'].format(number=number)}", f"{seller}: {STATUS[language].get(status, status)}"]
    hint = words.get("DONE" if status in ("COLLECTED", "DELIVERED") else status)
    if hint:
        lines += ["", hint]
    return "\n".join(lines)


def placed_message(language: str, order: CustomerOrder) -> str:
    words = WORDS[language]
    names = ", ".join(dict.fromkeys(group.supplier.name for group in order.groups))
    return "\n".join([words["placed"].format(number=order.number), words["sellers"].format(names=names),
                      "", words["follow"]])


def _recipient(session: Session, order: CustomerOrder) -> Customer | None:
    if not settings.telegram_bot_token or order.customer_id is None:
        return None
    customer = session.get(Customer, order.customer_id)
    if customer is None or customer.telegram_id is None or not customer.telegram_notify:
        return None
    return customer


def _queue(session: Session, customer: Customer, text: str, number: str) -> None:
    language = customer.language if customer.language in LANGUAGES else "uz"
    keyboard = app_button(WORDS[language]["open"], f"/tg?order={number}")
    session.info.setdefault(OUTBOX, []).append((customer.telegram_id, text, keyboard))


class TelegramNotifier:
    """Order news in the bot, for buyers whose account has Telegram (app/fulfillment.py)."""

    def send(self, session: Session, order: CustomerOrder, group: FulfillmentGroup, status: str) -> None:
        customer = _recipient(session, order)
        if customer is not None:
            language = customer.language if customer.language in LANGUAGES else "uz"
            _queue(session, customer, status_message(language, order.number, group.supplier.name, status), order.number)


def order_placed(session: Session, order: CustomerOrder) -> None:
    """A new order: a receipt in the bot (app/shop.py, before the order is committed)."""
    customer = _recipient(session, order)
    if customer is not None:
        language = customer.language if customer.language in LANGUAGES else "uz"
        _queue(session, customer, placed_message(language, order), order.number)


def _send_all(messages: list[tuple[int, str, dict | None]]) -> None:
    from app.telegram_login import _send

    for chat_id, text, keyboard in messages:
        _send(chat_id, text, keyboard)


def dispatch(messages: list[tuple[int, str, dict | None]]) -> None:
    """Sent in the background (tests replace this to keep them)."""
    threading.Thread(target=_send_all, args=(messages,), name="telegram-notify", daemon=True).start()


@event.listens_for(Session, "after_commit")
def _after_commit(session: Session) -> None:
    messages = session.info.pop(OUTBOX, None)
    if messages:
        dispatch(messages)


@event.listens_for(Session, "after_soft_rollback")
def _after_rollback(session: Session, _previous) -> None:
    if not session.in_transaction():  # the change was not saved: nothing to tell
        session.info.pop(OUTBOX, None)


# ---------- The app's own endpoints ----------

router = APIRouter(prefix=f"{settings.api_prefix}/tg", tags=["Telegram app"])


class TelegramUserOut(BaseModel):
    id: int
    first_name: str | None = None
    last_name: str | None = None
    username: str | None = None
    language: str
    photo_url: str | None = None


class SellerOut(BaseModel):
    id: int
    name: str
    city: str | None = None
    address: str | None = None
    phone: str | None = None
    telegram: str | None = None
    work_hours: str | None = None


class MeOut(BaseModel):
    # False: this Telegram has no account yet; it shares its phone in the bot to link one.
    linked: bool
    telegram: TelegramUserOut | None = None
    account: AccountOut | None = None
    notify: bool = True
    language: str = "uz"
    favourite_sellers: list[SellerOut] = []
    bot_username: str | None = None


def _telegram_out(user: dict) -> TelegramUserOut:
    return TelegramUserOut(id=user["id"], first_name=user.get("first_name"), last_name=user.get("last_name"),
                           username=user.get("username"), language=language_of(user.get("language_code")),
                           photo_url=user.get("photo_url"))


@router.get("/me", response_model=MeOut)
def me(request: Request, response: Response, session: SessionDep, customer: CustomerDep) -> MeOut:
    """Opened in Telegram: who this is. A signed-in browser (no Telegram data) works too,
    so the page can be looked at outside Telegram."""
    user = telegram_user(request.headers.get(HEADER))
    if user is None and customer is None:
        raise _refuse(401, "tg_required", "Open this page from the MegaParts bot in Telegram")
    out = MeOut(linked=customer is not None, telegram=_telegram_out(user) if user else None,
                bot_username=settings.telegram_bot_username.lstrip("@") or None,
                language=language_of(user.get("language_code")) if user else "uz")
    if customer is None:
        return out
    if user is not None:
        customer.telegram_username = user.get("username") or customer.telegram_username
        if customer.language is None:
            customer.language = out.language
        session.commit()
        # Links from the app to the site, opened in the same Telegram window, are signed in too.
        _set_cookie(response, customer)
    ids = [int(value) for value in customer.favourite_sellers or []]
    sellers = {supplier.id: supplier for supplier in session.scalars(select(Supplier).where(Supplier.id.in_(ids)))} if ids else {}
    out.account = account_out(session, customer)
    out.notify, out.language = customer.telegram_notify, customer.language or out.language
    out.favourite_sellers = [SellerOut(id=seller.id, name=seller.name, city=seller.city, address=seller.address,
                                       phone=seller.phone, telegram=seller.telegram, work_hours=seller.work_hours)
                             for seller in (sellers.get(value) for value in ids) if seller is not None]
    return out


class SettingsIn(BaseModel):
    notify: bool | None = None
    language: Literal["uz", "ru", "en"] | None = None


class SettingsOut(BaseModel):
    notify: bool
    language: str


@router.patch("/settings", response_model=SettingsOut)
def save_settings(payload: SettingsIn, customer: SignedIn, session: SessionDep) -> SettingsOut:
    if payload.notify is not None:
        customer.telegram_notify = payload.notify
    if payload.language is not None:
        customer.language = payload.language
    session.commit()
    return SettingsOut(notify=customer.telegram_notify, language=customer.language or "uz")


LINK_TEXT = {
    "uz": ("Kabinetni ochish uchun telefon raqamingizni yuboring (pastdagi tugma).", "📱 Telefon raqamni yuborish"),
    "ru": ("Чтобы открыть кабинет, отправьте свой номер телефона (кнопка ниже).", "📱 Отправить номер телефона"),
    "en": ("To open your account, share your phone number (the button below).", "📱 Share my phone number"),
}


@router.post("/ask-contact", status_code=204)
def ask_contact(request: Request) -> None:
    """For Telegram apps too old to ask for the phone themselves: the bot asks in the chat."""
    user = telegram_user(request.headers.get(HEADER))
    if user is None:
        raise _refuse(401, "tg_required", "Open this page from the MegaParts bot in Telegram")
    from app.telegram_login import _send

    text, button = LINK_TEXT[language_of(user.get("language_code"))]
    _send(user["id"], text, {"keyboard": [[{"text": button, "request_contact": True}]],
                             "resize_keyboard": True, "one_time_keyboard": True})


pages_router = APIRouter(include_in_schema=False)


@pages_router.get("/tg")
def telegram_app_page() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "tg.html", headers={"Cache-Control": "no-cache"})
