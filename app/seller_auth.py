"""Seller panel login: a login and password per seller.

- Staff create the login in the control panel (Sellers -> Details). The panel shows a
  temporary password once, to pass to the seller; the seller must choose their own at the
  first login. Staff can reset it (a new temporary password) or switch the login off.
- Passwords are scrypt hashes (app/accounts.py), never stored as text.
- The login is a signed cookie (``megaparts_seller``: seller id, version, expiry, signature),
  HttpOnly, SameSite=Strict, for SESSION_DAYS. A password change, a reset or switching the
  login off raises the seller's version, which ends every open login.
- Wrong passwords are throttled per login and per address.
- A seller sees only their own shop: every seller endpoint takes the seller from the cookie.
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
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts import _DUMMY_HASH, check_password, hash_password
from app.auth import LoginThrottle
from app.config import get_settings
from app.database import get_session
from app.models import Supplier

settings = get_settings()
SessionDep = Annotated[Session, Depends(get_session)]
STATIC = Path(__file__).parent / "static"
COOKIE = "megaparts_seller"
SESSION_DAYS = 14
MIN_PASSWORD = 8
LOGIN_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
_fallback_secret = secrets.token_hex(32)
login_throttle = LoginThrottle()
address_throttle = LoginThrottle()


def _refuse(status: int, code: str, message: str, **headers) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message}, headers=headers or None)


# ---------- The login cookie ----------


def _key() -> bytes:
    secret = settings.session_secret or _fallback_secret
    return hashlib.sha256(f"{secret}\x00seller".encode()).digest()


def _sign(payload: str) -> str:
    return hmac.new(_key(), payload.encode(), hashlib.sha256).hexdigest()


def issue_cookie(supplier: Supplier, now: float | None = None) -> str:
    expires = int((now or time.time()) + SESSION_DAYS * 86400)
    payload = f"{supplier.id}|{supplier.session_version}|{expires}"
    return f"{payload}|{_sign(payload)}"


def seller_from_cookie(session: Session, cookie: str | None, now: float | None = None) -> Supplier | None:
    if not cookie:
        return None
    try:
        supplier_id, version, expires, signature = cookie.split("|")
        payload = f"{int(supplier_id)}|{int(version)}|{int(expires)}"
    except ValueError:
        return None
    if not hmac.compare_digest(signature, _sign(payload)) or int(expires) < (now or time.time()):
        return None
    supplier = session.get(Supplier, int(supplier_id))
    if supplier is None or not supplier.password_hash or supplier.session_version != int(version):
        return None
    return supplier


def _set_cookie(response: Response, supplier: Supplier) -> None:
    response.set_cookie(COOKIE, issue_cookie(supplier), max_age=SESSION_DAYS * 86400, httponly=True,
                        samesite="strict", secure=settings.secure_cookies, path="/")


def _clear_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/", httponly=True, samesite="strict", secure=settings.secure_cookies)


def logged_in_seller(request: Request, session: SessionDep) -> Supplier:
    """The seller using the panel; 401 when not logged in, 403 until the temporary password
    is replaced."""
    supplier = seller_from_cookie(session, request.cookies.get(COOKIE))
    if supplier is None:
        raise _refuse(401, "login_required", "Log in first")
    if supplier.must_change_password:
        raise _refuse(403, "change_password", "Choose your own password first")
    return supplier


SellerDep = Annotated[Supplier, Depends(logged_in_seller)]


# ---------- Logging in ----------

router = APIRouter(prefix=f"{settings.api_prefix}/seller", tags=["Seller login"])


class LoginIn(BaseModel):
    login: str = Field(min_length=1, max_length=64)
    password: str = Field(max_length=200)


class MeOut(BaseModel):
    name: str
    login: str
    must_change_password: bool


def _me(supplier: Supplier) -> MeOut:
    return MeOut(name=supplier.name, login=supplier.login or "", must_change_password=supplier.must_change_password)


@router.post("/login", response_model=MeOut)
def login(payload: LoginIn, request: Request, response: Response, session: SessionDep) -> MeOut:
    name = payload.login.strip().lower()
    client = request.client.host if request.client else "unknown"
    wait = max(login_throttle.retry_after(name), address_throttle.retry_after(client))
    if wait:
        raise _refuse(429, "too_many", f"Too many wrong passwords. Try again in {(wait + 59) // 60} min.",
                      **{"Retry-After": str(wait)})
    supplier = session.scalar(select(Supplier).where(Supplier.login == name))
    # The hash is checked even for an unknown login, so the answer takes as long either way.
    valid = check_password(payload.password, supplier.password_hash if supplier and supplier.password_hash else _DUMMY_HASH)
    if supplier is None or not supplier.password_hash or not valid:
        login_throttle.fail(name)
        address_throttle.fail(client)
        raise _refuse(401, "wrong_login", "Wrong login or password")
    login_throttle.reset(name)
    supplier.last_login_at = datetime.now(UTC)
    session.commit()
    _set_cookie(response, supplier)
    return _me(supplier)


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    _clear_cookie(response)


@router.get("/me", response_model=MeOut)
def me(request: Request, session: SessionDep) -> MeOut:
    supplier = seller_from_cookie(session, request.cookies.get(COOKIE))
    if supplier is None:
        raise _refuse(401, "login_required", "Log in first")
    return _me(supplier)


class PasswordIn(BaseModel):
    current_password: str = Field(max_length=200)
    new_password: str = Field(max_length=200)


@router.post("/password", response_model=MeOut)
def change_password(payload: PasswordIn, request: Request, response: Response, session: SessionDep) -> MeOut:
    """Works with the temporary password too: that is how the first login ends."""
    supplier = seller_from_cookie(session, request.cookies.get(COOKIE))
    if supplier is None:
        raise _refuse(401, "login_required", "Log in first")
    client = request.client.host if request.client else "unknown"
    if address_throttle.retry_after(client):
        raise _refuse(429, "too_many", "Too many wrong passwords. Try again later.")
    if not check_password(payload.current_password, supplier.password_hash):
        address_throttle.fail(client)
        raise _refuse(401, "wrong_password", "The current password is wrong")
    if len(payload.new_password) < MIN_PASSWORD:
        raise _refuse(422, "password_short", f"The password needs at least {MIN_PASSWORD} characters")
    if payload.new_password == payload.current_password:
        raise _refuse(422, "password_same", "Choose a password different from the old one")
    supplier.password_hash = hash_password(payload.new_password)
    supplier.must_change_password = False
    # Every other open login ends; this one continues with a new cookie.
    supplier.session_version += 1
    session.commit()
    _set_cookie(response, supplier)
    return _me(supplier)


# ---------- Staff: create, reset or switch off a seller's login ----------

admin_router = APIRouter(prefix="/api/admin/panel/sellers", tags=["Control panel"])


class CredentialsIn(BaseModel):
    login: str | None = Field(default=None, max_length=64)


class CredentialsOut(BaseModel):
    login: str
    temporary_password: str


def _temporary_password() -> str:
    alphabet = "abcdefghjkmnpqrstuvwxyz23456789"
    return "".join(secrets.choice(alphabet) for _ in range(10))


@admin_router.post("/{supplier_id}/login", response_model=CredentialsOut)
def set_credentials(supplier_id: int, payload: CredentialsIn, session: SessionDep) -> CredentialsOut:
    """Create the login, or reset the password: a temporary one the seller must replace."""
    supplier = session.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Seller not found")
    name = (payload.login or supplier.login or "").strip().lower()
    if not LOGIN_PATTERN.match(name):
        raise _refuse(422, "login_invalid", "3-64 characters: latin letters, digits, dot, dash or underscore")
    taken = session.scalar(select(Supplier.id).where(Supplier.login == name, Supplier.id != supplier.id))
    if taken:
        raise _refuse(409, "login_taken", "Another seller already has this login")
    temporary = _temporary_password()
    supplier.login = name
    supplier.password_hash = hash_password(temporary)
    supplier.must_change_password = True
    supplier.session_version += 1
    session.commit()
    login_throttle.reset(name)
    return CredentialsOut(login=name, temporary_password=temporary)


@admin_router.delete("/{supplier_id}/login", status_code=204)
def remove_credentials(supplier_id: int, session: SessionDep) -> None:
    """The seller can no longer log in; open logins end at once."""
    supplier = session.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Seller not found")
    supplier.password_hash = None
    supplier.must_change_password = False
    supplier.session_version += 1
    session.commit()


# ---------- Pages ----------

pages_router = APIRouter(include_in_schema=False)
NO_INDEX = {"X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer"}


@pages_router.get("/seller")
def seller_page() -> FileResponse:
    return FileResponse(STATIC / "seller.html", headers=NO_INDEX)


@pages_router.get("/seller/{anything:path}")
def old_seller_link(anything: str) -> RedirectResponse:
    """The private links of before lead to the login page and open nothing."""
    return RedirectResponse("/seller", status_code=303)
