"""Customer accounts: a phone number and a password.

An account keeps the buyer's orders and reservations on every device, their name, phone and
delivery addresses (filled in at checkout), their cars and favourite sellers. What a buyer
did on a browser before logging in moves into the account at the first login there.

- Passwords are stored as scrypt hashes, never as text.
- The login is a signed cookie (``megaparts_customer``: id, version, expiry, signature),
  HttpOnly and SameSite=Lax, for 30 days. "Log out everywhere" and a password change raise
  the account's version, which ends every older login.
- Wrong passwords are throttled per phone number and per address.
- Signing in with an SMS code is app/sms_login.py. Once real SMS work (SMS_PROVIDER=eskiz),
  the code is the only way in besides Telegram: password login, sign-up with a password and
  changing the phone with a password stop. Before that, staff reset a forgotten password in
  Admin -> Customers, which shows a one-time temporary password to read to the buyer.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.auth import LoginThrottle
from app.config import get_settings
from app.database import get_session
from app.models import (
    Customer,
    CustomerAddress,
    CustomerOrder,
    ReservationRequest,
)
from app.schemas import AddressIn
from app.sms import real_sms, sms_login_on
from app.tg_webapp import HEADER as TG_HEADER
from app.tg_webapp import telegram_user

settings = get_settings()
SessionDep = Annotated[Session, Depends(get_session)]
COOKIE = "megaparts_customer"
SESSION_DAYS = 30
MIN_PASSWORD = 8
MAX_ADDRESSES = 10
MAX_GARAGE = 10
MAX_FAVOURITES = 50
_fallback_secret = secrets.token_hex(32)
# Separate counters: one person guessing many phones, and many guesses at one phone.
phone_throttle = LoginThrottle()
address_throttle = LoginThrottle()


def _refuse(status: int, code: str, message: str, **headers) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message}, headers=headers or None)


# ---------- Phones and passwords ----------


def normalize_phone(value: str) -> str | None:
    """+998901234567 from "90 123 45 67", "+998 (90) 123-45-67" or "998901234567"; other
    countries with their + code. None when it is not a phone number."""
    text = value.strip()
    digits = re.sub(r"\D", "", text)
    if len(digits) == 9:
        digits = "998" + digits
    if digits.startswith("998"):
        return f"+{digits}" if len(digits) == 12 else None
    if text.startswith("+") and 10 <= len(digits) <= 15:
        return f"+{digits}"
    return None


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${digest.hex()}"


def check_password(password: str, stored: str | None) -> bool:
    if not stored:  # an account made through Telegram has no password until one is set
        return False
    try:
        kind, n, r, p, salt, digest = stored.split("$")
        if kind != "scrypt":
            return False
        candidate = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r),
                                   p=int(p), dklen=len(bytes.fromhex(digest)))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate.hex(), digest)


# A fixed hash checked when the phone has no account, so both cases take the same time.
_DUMMY_HASH = hash_password(secrets.token_hex(8))


# ---------- The login cookie ----------


def _key() -> bytes:
    secret = settings.session_secret or _fallback_secret
    return hashlib.sha256(f"{secret}\x00customer".encode()).digest()


def _sign(payload: str) -> str:
    return hmac.new(_key(), payload.encode(), hashlib.sha256).hexdigest()


def issue_cookie(customer: Customer, now: float | None = None) -> str:
    expires = int((now or time.time()) + SESSION_DAYS * 86400)
    payload = f"{customer.id}|{customer.session_version}|{expires}"
    return f"{payload}|{_sign(payload)}"


def customer_from_cookie(session: Session, cookie: str | None, now: float | None = None) -> Customer | None:
    if not cookie:
        return None
    try:
        customer_id, version, expires, signature = cookie.split("|")
        payload = f"{int(customer_id)}|{int(version)}|{int(expires)}"
    except ValueError:
        return None
    if not hmac.compare_digest(signature, _sign(payload)) or int(expires) < (now or time.time()):
        return None
    customer = session.get(Customer, int(customer_id))
    if customer is None or customer.session_version != int(version):
        return None
    return customer


def current_customer(request: Request, session: SessionDep) -> Customer | None:
    """The logged-in buyer, or None (a dependency for any endpoint).

    The Telegram app (/tg) proves who it is with Telegram's signed data in a header instead,
    which works where a cookie may not (Telegram on the web shows apps in a frame). Then it
    is the buyer whose Telegram that is, or nobody when that Telegram has no account yet.
    """
    init_data = request.headers.get(TG_HEADER)
    if init_data:
        user = telegram_user(init_data)
        if user is None:
            return None
        return session.scalar(select(Customer).where(Customer.telegram_id == user["id"]))
    return customer_from_cookie(session, request.cookies.get(COOKIE))


CustomerDep = Annotated[Customer | None, Depends(current_customer)]


def require_customer(customer: CustomerDep) -> Customer:
    if customer is None:
        raise _refuse(401, "login_required", "Log in first")
    return customer


SignedIn = Annotated[Customer, Depends(require_customer)]


def _set_cookie(response: Response, customer: Customer) -> None:
    response.set_cookie(COOKIE, issue_cookie(customer), max_age=SESSION_DAYS * 86400, httponly=True,
                        samesite="lax", secure=settings.secure_cookies, path="/")


def _clear_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/", httponly=True, samesite="lax", secure=settings.secure_cookies)


def claim_browser(session: Session, customer: Customer, session_id: str | None) -> int:
    """What this browser ordered and reserved before logging in now belongs to the account."""
    if not session_id:
        return 0
    moved = 0
    for model in (CustomerOrder, ReservationRequest):
        result = session.execute(update(model).where(model.session_id == session_id,
                                                     model.customer_id.is_(None))
                                 .values(customer_id=customer.id))
        moved += result.rowcount or 0
    return moved


def owns(customer: Customer | None, session_id: str | None, row) -> bool:
    """Whether a buyer (this browser, or their account) may see an order or reservation."""
    if customer is not None and row.customer_id == customer.id:
        return True
    return bool(session_id) and hmac.compare_digest(row.session_id, session_id)


def mine(model, customer: Customer | None, session_id: str):
    """The SQL condition for a buyer's own orders or reservations."""
    if customer is None:
        return model.session_id == session_id
    return or_(model.session_id == session_id, model.customer_id == customer.id)


# ---------- What the pages see ----------


class AddressOut(BaseModel):
    id: int
    label: str | None = None
    region: str
    district: str
    street: str
    building: str
    apartment: str | None = None
    details: str | None = None
    courier_note: str | None = None
    is_default: bool


class AccountOut(BaseModel):
    name: str
    phone: str
    phone_verified: bool
    has_password: bool = True
    telegram_username: str | None = None
    telegram_linked: bool = False
    created_at: datetime
    addresses: list[AddressOut]
    garage: list[dict]
    favourite_sellers: list[int]
    orders: int


def account_out(session: Session, customer: Customer) -> AccountOut:
    return AccountOut(
        name=customer.name, phone=customer.phone, phone_verified=customer.phone_verified,
        has_password=bool(customer.password_hash), telegram_username=customer.telegram_username,
        telegram_linked=customer.telegram_id is not None, created_at=customer.created_at,
        # The default first, then in the order they were saved.
        addresses=[AddressOut.model_validate(address, from_attributes=True) for address in
                   sorted(customer.addresses, key=lambda entry: (not entry.is_default, entry.id or 0))],
        garage=list(customer.garage or []), favourite_sellers=[int(value) for value in customer.favourite_sellers or []],
        orders=session.scalar(select(func.count()).select_from(CustomerOrder)
                              .where(CustomerOrder.customer_id == customer.id)) or 0,
    )


# ---------- Signing up and in ----------

router = APIRouter(prefix=f"{settings.api_prefix}/account", tags=["Customer accounts"])


class PasswordField(BaseModel):
    password: str = Field(max_length=200)


class Register(PasswordField):
    phone: str = Field(min_length=1, max_length=30)
    name: str = Field(min_length=2, max_length=200)
    session_id: str | None = Field(default=None, max_length=100)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Write your name")
        return value


class Login(PasswordField):
    phone: str = Field(min_length=1, max_length=30)
    session_id: str | None = Field(default=None, max_length=100)


def _strong_enough(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise _refuse(422, "password_short", f"The password needs at least {MIN_PASSWORD} characters")


def _passwords_allowed() -> None:
    if real_sms():
        raise _refuse(403, "password_login_off", "Sign in with an SMS code")


def _phone_or_refuse(value: str) -> str:
    phone = normalize_phone(value)
    if phone is None:
        raise _refuse(422, "phone_invalid", "Write the phone number as +998 90 123 45 67")
    return phone


@router.post("/register", response_model=AccountOut, status_code=201)
def register(payload: Register, response: Response, session: SessionDep) -> AccountOut:
    _passwords_allowed()
    phone = _phone_or_refuse(payload.phone)
    _strong_enough(payload.password)
    if session.scalar(select(Customer.id).where(Customer.phone == phone)) is not None:
        raise _refuse(409, "phone_taken", "This phone number already has an account: log in")
    customer = Customer(phone=phone, name=payload.name, password_hash=hash_password(payload.password),
                        session_version=1, garage=[], favourite_sellers=[],
                        created_at=datetime.now(UTC), last_login_at=datetime.now(UTC))
    session.add(customer)
    session.flush()
    claim_browser(session, customer, payload.session_id)
    session.commit()
    _set_cookie(response, customer)
    return account_out(session, customer)


@router.post("/login", response_model=AccountOut)
def login(payload: Login, request: Request, response: Response, session: SessionDep) -> AccountOut:
    _passwords_allowed()
    phone = normalize_phone(payload.phone) or payload.phone.strip()
    client = request.client.host if request.client else "unknown"
    wait = max(phone_throttle.retry_after(phone), address_throttle.retry_after(client))
    if wait:
        raise _refuse(429, "too_many", f"Too many wrong passwords. Try again in {(wait + 59) // 60} min.",
                      **{"Retry-After": str(wait)})
    customer = session.scalar(select(Customer).where(Customer.phone == phone))
    # The hash is checked even for an unknown phone, so the answer takes as long either way.
    valid = check_password(payload.password, customer.password_hash if customer else _DUMMY_HASH)
    if customer is None or not valid:
        phone_throttle.fail(phone)
        address_throttle.fail(client)
        raise _refuse(401, "wrong_login", "Wrong phone number or password")
    phone_throttle.reset(phone)
    customer.last_login_at = datetime.now(UTC)
    claim_browser(session, customer, payload.session_id)
    session.commit()
    _set_cookie(response, customer)
    return account_out(session, customer)


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    _clear_cookie(response)


@router.post("/logout-all", status_code=204)
def logout_everywhere(customer: SignedIn, response: Response, session: SessionDep) -> None:
    customer.session_version += 1
    session.commit()
    _clear_cookie(response)


@router.get("", response_model=AccountOut)
def my_account(customer: SignedIn, session: SessionDep) -> AccountOut:
    return account_out(session, customer)


class SessionOut(BaseModel):
    account: AccountOut | None = None
    # Whether "log in with Telegram" is set up (a bot token in .env).
    telegram_login: bool = False
    # SMS codes (app/sms_login.py): on at all, and only a test (codes shown to staff).
    sms_login: bool = False
    sms_test: bool = False
    # Off once real SMS work: then the code is the way in.
    password_login: bool = True


@router.get("/session", response_model=SessionOut)
def who_is_logged_in(customer: CustomerDep, session: SessionDep) -> SessionOut:
    """Every page asks this; a visitor who is not logged in is an answer, not an error."""
    return SessionOut(account=account_out(session, customer) if customer else None,
                      telegram_login=bool(settings.telegram_bot_token and settings.telegram_bot_username),
                      sms_login=sms_login_on(), sms_test=sms_login_on() and not real_sms(), password_login=not real_sms())


class ProfileIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=200)
    phone: str | None = Field(default=None, min_length=1, max_length=30)
    # Changing the phone, the login, needs the password.
    password: str | None = Field(default=None, max_length=200)


@router.patch("", response_model=AccountOut)
def edit_profile(payload: ProfileIn, customer: SignedIn, session: SessionDep) -> AccountOut:
    if payload.name is not None:
        customer.name = " ".join(payload.name.split())
    if payload.phone is not None:
        phone = _phone_or_refuse(payload.phone)
        if phone != customer.phone:
            if real_sms():
                raise _refuse(403, "use_sms_code", "Confirm the new number with an SMS code")
            if not payload.password or not check_password(payload.password, customer.password_hash):
                raise _refuse(403, "password_wrong", "Your password is needed to change the phone number")
            if session.scalar(select(Customer.id).where(Customer.phone == phone)) is not None:
                raise _refuse(409, "phone_taken", "Another account has this phone number")
            customer.phone, customer.phone_verified = phone, False
    session.commit()
    return account_out(session, customer)


class PasswordChange(BaseModel):
    current: str = Field(default="", max_length=200)  # not asked when there is none yet
    new: str = Field(max_length=200)


@router.post("/password", status_code=204)
def change_password(payload: PasswordChange, customer: SignedIn, response: Response, session: SessionDep) -> None:
    _passwords_allowed()
    if customer.password_hash and not check_password(payload.current, customer.password_hash):
        raise _refuse(403, "password_wrong", "The current password is wrong")
    _strong_enough(payload.new)
    customer.password_hash = hash_password(payload.new)
    customer.session_version += 1  # other devices log in again; this one stays
    session.commit()
    _set_cookie(response, customer)


# ---------- Addresses ----------


class AddressSave(AddressIn):
    label: str | None = Field(default=None, max_length=60)
    is_default: bool = False


def _own_address(customer: Customer, address_id: int) -> CustomerAddress:
    address = next((entry for entry in customer.addresses if entry.id == address_id), None)
    if address is None:
        raise HTTPException(status_code=404, detail="Address not found")
    return address


def _store_address(customer: Customer, address: CustomerAddress, payload: AddressSave) -> None:
    for key, value in payload.model_dump().items():
        setattr(address, key, value)
    if payload.is_default or len(customer.addresses) == 1:
        for other in customer.addresses:
            other.is_default = other is address


@router.post("/addresses", response_model=AccountOut, status_code=201)
def add_address(payload: AddressSave, customer: SignedIn, session: SessionDep) -> AccountOut:
    same = next((entry for entry in customer.addresses
                 if (entry.region, entry.district, entry.street, entry.building, entry.apartment)
                 == (payload.region, payload.district, payload.street, payload.building, payload.apartment)), None)
    if same is None:
        if len(customer.addresses) >= MAX_ADDRESSES:
            raise _refuse(409, "too_many_addresses", f"Up to {MAX_ADDRESSES} addresses")
        same = CustomerAddress(created_at=datetime.now(UTC))
        customer.addresses.append(same)
    _store_address(customer, same, payload)
    session.commit()
    return account_out(session, customer)


@router.put("/addresses/{address_id}", response_model=AccountOut)
def edit_address(address_id: int, payload: AddressSave, customer: SignedIn, session: SessionDep) -> AccountOut:
    _store_address(customer, _own_address(customer, address_id), payload)
    session.commit()
    return account_out(session, customer)


@router.delete("/addresses/{address_id}", response_model=AccountOut)
def delete_address(address_id: int, customer: SignedIn, session: SessionDep) -> AccountOut:
    address = _own_address(customer, address_id)
    customer.addresses.remove(address)
    if address.is_default and customer.addresses:
        customer.addresses[0].is_default = True
    session.commit()
    return account_out(session, customer)


# ---------- Cars and favourite sellers ----------


class CarIn(BaseModel):
    make: str = Field(max_length=150)
    model: str | None = Field(default=None, max_length=300)
    vehicle_id: str | None = Field(default=None, max_length=64)
    generation: str | None = Field(default=None, max_length=300)
    vin: str | None = Field(default=None, max_length=17)


class PreferencesIn(BaseModel):
    garage: list[CarIn] | None = Field(default=None, max_length=MAX_GARAGE)
    favourite_sellers: list[int] | None = Field(default=None, max_length=MAX_FAVOURITES)


@router.put("/preferences", response_model=AccountOut)
def save_preferences(payload: PreferencesIn, customer: SignedIn, session: SessionDep) -> AccountOut:
    """The browser's garage and favourite sellers, kept on the account."""
    if payload.garage is not None:
        customer.garage = [car.model_dump(exclude_none=True) for car in payload.garage]
    if payload.favourite_sellers is not None:
        customer.favourite_sellers = list(dict.fromkeys(payload.favourite_sellers))
    session.commit()
    return account_out(session, customer)


# ---------- Staff: Admin -> Customers ----------

admin_router = APIRouter(prefix="/api/admin/customers", tags=["Customers admin"])


class AdminCustomerOut(BaseModel):
    id: int
    name: str
    phone: str
    phone_verified: bool
    telegram_username: str | None = None
    created_at: datetime
    last_login_at: datetime | None = None
    orders: int


@admin_router.get("", response_model=list[AdminCustomerOut])
def admin_customers(session: SessionDep, q: str | None = None) -> list[AdminCustomerOut]:
    orders = (select(CustomerOrder.customer_id, func.count().label("n"))
              .group_by(CustomerOrder.customer_id).subquery())
    stmt = (select(Customer, func.coalesce(orders.c.n, 0))
            .outerjoin(orders, orders.c.customer_id == Customer.id)
            .order_by(Customer.created_at.desc()).limit(200))
    if q and q.strip():
        text = q.strip()[:100]
        digits = re.sub(r"\D", "", text)
        stmt = stmt.where(or_(Customer.name.ilike(f"%{text}%"),
                              *([Customer.phone.contains(digits)] if len(digits) >= 3 else [])))
    return [AdminCustomerOut(id=customer.id, name=customer.name, phone=customer.phone,
                             phone_verified=customer.phone_verified,
                             telegram_username=customer.telegram_username, created_at=customer.created_at,
                             last_login_at=customer.last_login_at, orders=count)
            for customer, count in session.execute(stmt)]


@admin_router.post("/{customer_id}/reset-password")
def admin_reset_password(customer_id: int, session: SessionDep) -> dict:
    """A buyer who forgot their password calls in: a temporary one to read to them. Every
    login they have ends; they change it on their profile page."""
    customer = session.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    temporary = "".join(secrets.choice(alphabet) for _ in range(10))
    customer.password_hash = hash_password(temporary)
    customer.session_version += 1
    session.commit()
    return {"temporary_password": temporary}


pages_router = APIRouter(include_in_schema=False)


@pages_router.get("/admin/customers")
def customers_admin_page() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "customers-admin.html")
