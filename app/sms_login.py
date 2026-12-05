"""Sign in with a one-time SMS code.

1. The buyer writes their phone; the site sends a 6-digit code (5 minutes, 5 tries) and
   answers with a token that ties the code to this browser.
2. They type the code. A known phone signs in; a new phone gives its name next and the
   account is made. Either way the phone is confirmed (`Customer.phone_verified`).
3. A signed-in buyer confirms a new phone number the same way (purpose PHONE).

Each SMS costs money and could be abused to send many, so before sending: one code a
minute per phone, 5 an hour and 10 a day per phone, 10 an hour and 30 a day per address,
and SMS_DAILY_LIMIT for the whole site. Only Uzbek numbers (+998). Codes are stored hashed.

The sender is app/sms.py: test mode ("log") shows codes to staff in Admin -> Customers.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select

from app.accounts import (
    AccountOut,
    CustomerDep,
    SessionDep,
    _refuse,
    _set_cookie,
    account_out,
    claim_browser,
    normalize_phone,
)
from app.config import get_settings
from app.models import Customer, SmsCode
from app.sms import LogSender, SmsFailed, SmsNotConfigured, get_sender

settings = get_settings()
CODE_MINUTES = 5
NAME_MINUTES = 15  # after a right code, time to write the name
MAX_ATTEMPTS = 5
RESEND_SECONDS = 60
PHONE_HOURLY, PHONE_DAILY = 5, 10
ADDRESS_HOURLY, ADDRESS_DAILY = 10, 30
TASHKENT = ZoneInfo("Asia/Tashkent")


def _now() -> datetime:
    return datetime.now(UTC)


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _hash(token: str, code: str) -> str:
    return hashlib.sha256(f"{token}:{code}".encode()).hexdigest()


def _client(request: Request) -> str:
    return request.client.host if request.client else "unknown"


router = APIRouter(prefix=f"{settings.api_prefix}/account/sms", tags=["Customer accounts"])


class StartIn(BaseModel):
    phone: str = Field(min_length=1, max_length=30)
    purpose: str = Field(default="LOGIN", pattern="^(LOGIN|PHONE)$")
    session_id: str | None = Field(default=None, max_length=100)


class StartOut(BaseModel):
    token: str
    phone: str
    expires_in: int
    resend_in: int
    test_mode: bool


def _count(session, *conditions) -> int:
    return session.scalar(select(func.count()).select_from(SmsCode).where(*conditions)) or 0


def _check_limits(session, phone: str, client: str) -> None:
    now = _now()
    last = session.scalar(select(func.max(SmsCode.created_at)).where(SmsCode.phone == phone))
    if last is not None:
        wait = RESEND_SECONDS - int((now - _aware(last)).total_seconds())
        if wait > 0:
            raise _refuse(429, "sms_wait", f"A code was just sent. Ask again in {wait} s.", **{"Retry-After": str(wait)})
    hour, day = now - timedelta(hours=1), now - timedelta(days=1)
    if (_count(session, SmsCode.phone == phone, SmsCode.created_at >= hour) >= PHONE_HOURLY
            or _count(session, SmsCode.phone == phone, SmsCode.created_at >= day) >= PHONE_DAILY
            or _count(session, SmsCode.client_ip == client, SmsCode.created_at >= hour) >= ADDRESS_HOURLY
            or _count(session, SmsCode.client_ip == client, SmsCode.created_at >= day) >= ADDRESS_DAILY):
        raise _refuse(429, "sms_too_many", "Too many codes asked for. Try again later.")
    midnight = datetime.now(TASHKENT).replace(hour=0, minute=0, second=0, microsecond=0)
    if _count(session, SmsCode.created_at >= midnight, SmsCode.status != "FAILED") >= settings.sms_daily_limit:
        raise _refuse(503, "sms_daily_limit", "Sign-in by SMS is paused for today. Try Telegram or call MegaParts.")


@router.post("/start", response_model=StartOut)
def start(payload: StartIn, request: Request, session: SessionDep, customer: CustomerDep) -> StartOut:
    sender = get_sender()
    if sender.name == "none":
        raise _refuse(404, "sms_off", "Sign-in by SMS is not switched on")
    phone = normalize_phone(payload.phone)
    if phone is None:
        raise _refuse(422, "phone_invalid", "Write the phone number as +998 90 123 45 67")
    if not phone.startswith("+998"):
        raise _refuse(422, "phone_not_uz", "Codes go to Uzbek numbers (+998) only")
    if payload.purpose == "PHONE":
        if customer is None:
            raise _refuse(401, "login_required", "Log in first")
        if phone == customer.phone:
            raise _refuse(422, "phone_same", "This is already your number")
        if session.scalar(select(Customer.id).where(Customer.phone == phone)) is not None:
            raise _refuse(409, "phone_taken", "Another account has this phone number")
    client = _client(request)
    _check_limits(session, phone, client)
    token, code = secrets.token_urlsafe(24), f"{secrets.randbelow(10**6):06d}"
    row = SmsCode(token=token, phone=phone, purpose=payload.purpose, status="SENT",
                  customer_id=customer.id if payload.purpose == "PHONE" else None,
                  code_hash=_hash(token, code), attempts=0, client_ip=client, session_id=payload.session_id,
                  created_at=_now(), expires_at=_now() + timedelta(minutes=CODE_MINUTES))
    session.add(row)
    session.commit()  # counted against the limits even if the sending fails
    try:
        sender.send(phone, settings.sms_code_text.format(code=code))
    except (SmsFailed, SmsNotConfigured) as error:
        row.status = "FAILED"
        session.commit()
        raise _refuse(502, "sms_failed", "The SMS could not be sent. Try again in a minute.") from error
    return StartOut(token=token, phone=phone, expires_in=CODE_MINUTES * 60, resend_in=RESEND_SECONDS,
                    test_mode=not sender.real)


class VerifyIn(BaseModel):
    token: str = Field(min_length=10, max_length=64)
    code: str = Field(min_length=1, max_length=12)
    session_id: str | None = Field(default=None, max_length=100)


class VerifyOut(BaseModel):
    # Signed in (or the new phone saved); None when a new buyer gives their name next.
    account: AccountOut | None = None
    needs_name: bool = False


def _sign_in(session, customer: Customer, response: Response, session_id: str | None) -> AccountOut:
    customer.phone_verified = True
    customer.last_login_at = _now()
    claim_browser(session, customer, session_id)
    session.commit()
    _set_cookie(response, customer)
    return account_out(session, customer)


@router.post("/verify", response_model=VerifyOut)
def verify(payload: VerifyIn, response: Response, session: SessionDep, customer: CustomerDep) -> VerifyOut:
    row = session.get(SmsCode, payload.token)
    if row is None or row.status != "SENT" or _aware(row.expires_at) < _now():
        raise _refuse(410, "code_expired", "The code has expired. Ask for a new one.")
    code = "".join(ch for ch in payload.code if ch.isdigit())
    if not hmac.compare_digest(row.code_hash, _hash(row.token, code)):
        row.attempts += 1
        if row.attempts >= MAX_ATTEMPTS:
            row.status = "FAILED"
            session.commit()
            raise _refuse(410, "code_expired", "Too many wrong codes. Ask for a new one.")
        session.commit()
        raise _refuse(401, "code_wrong", "Wrong code")

    if row.purpose == "PHONE":
        if customer is None or customer.id != row.customer_id:
            raise _refuse(401, "login_required", "Log in first")
        if session.scalar(select(Customer.id).where(Customer.phone == row.phone, Customer.id != customer.id)) is not None:
            raise _refuse(409, "phone_taken", "Another account has this phone number")
        row.status = "USED"
        customer.phone, customer.phone_verified = row.phone, True
        session.commit()
        return VerifyOut(account=account_out(session, customer))

    known = session.scalar(select(Customer).where(Customer.phone == row.phone))
    if known is None:
        row.status = "VERIFIED"
        row.expires_at = _now() + timedelta(minutes=NAME_MINUTES)
        session.commit()
        return VerifyOut(needs_name=True)
    row.status = "USED"
    return VerifyOut(account=_sign_in(session, known, response, payload.session_id or row.session_id))


class FinishIn(BaseModel):
    token: str = Field(min_length=10, max_length=64)
    name: str = Field(min_length=2, max_length=200)
    session_id: str | None = Field(default=None, max_length=100)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Write your name")
        return value


@router.post("/finish", response_model=AccountOut, status_code=201)
def finish(payload: FinishIn, response: Response, session: SessionDep) -> AccountOut:
    """A new phone whose code was right: the account is made with the name given."""
    row = session.get(SmsCode, payload.token)
    if row is None or row.status != "VERIFIED" or row.purpose != "LOGIN" or _aware(row.expires_at) < _now():
        raise _refuse(410, "code_expired", "Start again: ask for a new code.")
    row.status = "USED"
    customer = session.scalar(select(Customer).where(Customer.phone == row.phone))
    if customer is None:  # nobody signed up with this phone meanwhile
        customer = Customer(phone=row.phone, name=payload.name, password_hash=None, session_version=1,
                            garage=[], favourite_sellers=[], created_at=_now())
        session.add(customer)
        session.flush()
    return _sign_in(session, customer, response, payload.session_id or row.session_id)


# ---------- Staff: the codes test mode "sent" ----------

admin_router = APIRouter(prefix="/api/admin/customers", tags=["Customers admin"])


class TestSmsOut(BaseModel):
    phone: str
    text: str
    at: datetime


@admin_router.get("/test-sms", response_model=list[TestSmsOut])
def test_sms() -> list[TestSmsOut]:
    """Test mode only: what would have gone out, newest first (kept in memory, last 50)."""
    if get_sender().name != "log":
        return []
    return [TestSmsOut(**entry) for entry in LogSender.sent]

