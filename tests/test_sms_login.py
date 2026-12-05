# ruff: noqa: F811 -- pytest fixtures shared from test_fulfillment are used as parameters
"""Signing in with an SMS code (app/sms_login.py, app/sms.py)."""

import io
import json
import re
import urllib.error
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import sms, sms_login
from app.config import get_settings
from app.models import Customer, SmsCode
from app.sms import EskizSender, LogSender, SmsSender
from tests.conftest import admin_login
from tests.test_fulfillment import client, engine  # noqa: F401 (fixtures)

PHONE = "+998 90 765 43 21"


class RealSender(SmsSender):
    """Stands in for Eskiz: real SMS, kept here instead of sent."""

    name = "eskiz"
    real = True

    def __init__(self):
        self.sent = []

    def send(self, phone, text):
        self.sent.append((phone, text))


@pytest.fixture
def test_mode(monkeypatch):
    monkeypatch.setattr(get_settings(), "sms_provider", "log")
    LogSender.sent.clear()
    yield
    LogSender.sent.clear()


@pytest.fixture
def real_mode(monkeypatch):
    sender = RealSender()
    monkeypatch.setattr(sms, "get_sender", lambda: sender)
    monkeypatch.setattr(sms_login, "get_sender", lambda: sender)
    return sender


def last_code(text=None):
    text = text or LogSender.sent[0]["text"]
    return re.search(r"\d{6}", text).group()


def start(client, phone=PHONE, **extra):
    return client.post("/api/v1/account/sms/start", json={"phone": phone, **extra})


def test_without_an_sms_service_the_site_keeps_passwords(client) -> None:
    session = client.get("/api/v1/account/session").json()
    assert session["sms_login"] is False and session["password_login"] is True
    assert start(client).json()["detail"]["code"] == "sms_off"


def test_a_new_buyer_signs_up_with_a_code_and_a_name(client, engine, test_mode) -> None:
    session = client.get("/api/v1/account/session").json()
    assert session["sms_login"] and session["sms_test"] and session["password_login"]
    started = start(client)
    assert started.status_code == 200, started.text
    body = started.json()
    assert body["phone"] == "+998907654321" and body["test_mode"] is True and body["resend_in"] == 60
    assert LogSender.sent[0]["phone"] == "+998907654321"
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"
    assert client.post("/api/v1/account/sms/verify", json={"token": body["token"], "code": wrong}).json()["detail"]["code"] == "code_wrong"
    verified = client.post("/api/v1/account/sms/verify", json={"token": body["token"], "code": code}).json()
    assert verified == {"account": None, "needs_name": True}
    made = client.post("/api/v1/account/sms/finish", json={"token": body["token"], "name": " Aziz  Karimov "})
    assert made.status_code == 201, made.text
    assert made.json()["name"] == "Aziz Karimov" and made.json()["phone_verified"] is True
    assert client.get("/api/v1/account").json()["phone"] == "+998907654321"
    # The code works once.
    again = client.post("/api/v1/account/sms/finish", json={"token": body["token"], "name": "Someone"})
    assert again.json()["detail"]["code"] == "code_expired"
    with Session(engine) as db:
        assert db.scalar(select(Customer).where(Customer.phone == "+998907654321")).password_hash is None


def test_a_known_phone_signs_in_straight_away(client, engine, test_mode) -> None:
    client.post("/api/v1/account/register", json={"phone": PHONE, "name": "Aziz", "password": "kalodka-2026"})
    client.post("/api/v1/account/logout")
    token = start(client).json()["token"]
    signed = client.post("/api/v1/account/sms/verify", json={"token": token, "code": last_code()}).json()
    assert signed["needs_name"] is False and signed["account"]["name"] == "Aziz"
    assert signed["account"]["phone_verified"] is True
    assert client.get("/api/v1/account").status_code == 200


def test_five_wrong_codes_end_the_code(client, test_mode) -> None:
    token = start(client).json()["token"]
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"
    answers = [client.post("/api/v1/account/sms/verify", json={"token": token, "code": wrong}).json()["detail"]["code"] for _ in range(5)]
    assert answers == ["code_wrong"] * 4 + ["code_expired"]
    assert client.post("/api/v1/account/sms/verify", json={"token": token, "code": code}).json()["detail"]["code"] == "code_expired"


def test_an_old_code_is_refused(client, engine, test_mode) -> None:
    token = start(client).json()["token"]
    with Session(engine) as db:
        db.get(SmsCode, token).expires_at = datetime.now(UTC) - timedelta(seconds=1)
        db.commit()
    assert client.post("/api/v1/account/sms/verify", json={"token": token, "code": last_code()}).json()["detail"]["code"] == "code_expired"


def test_sms_are_limited_so_nobody_can_run_up_the_bill(client, engine, test_mode, monkeypatch) -> None:
    assert start(client, "+7 916 123 45 67").json()["detail"]["code"] == "phone_not_uz"
    assert start(client, "123").json()["detail"]["code"] == "phone_invalid"
    assert start(client).status_code == 200
    wait = start(client)
    assert wait.status_code == 429 and wait.json()["detail"]["code"] == "sms_wait" and int(wait.headers["Retry-After"]) > 50
    # Five codes this hour for one phone is the most.
    with Session(engine) as db:
        for n in range(4):
            db.add(SmsCode(token=f"old-{n}-0123456789", phone="+998907654321", code_hash="x", client_ip="10.0.0.9",
                           created_at=datetime.now(UTC) - timedelta(minutes=10 + n), expires_at=datetime.now(UTC)))
        db.query(SmsCode).filter(SmsCode.client_ip == "testclient").update(
            {SmsCode.created_at: datetime.now(UTC) - timedelta(minutes=5)})
        db.commit()
    assert start(client).json()["detail"]["code"] == "sms_too_many"
    # The site-wide daily cap.
    monkeypatch.setattr(get_settings(), "sms_daily_limit", 5)
    assert start(client, "+998 91 000 00 01").json()["detail"]["code"] == "sms_daily_limit"


def test_with_real_sms_the_code_is_the_only_way_in(client, real_mode) -> None:
    session = client.get("/api/v1/account/session").json()
    assert session["sms_login"] and not session["sms_test"] and session["password_login"] is False
    refused = client.post("/api/v1/account/register", json={"phone": PHONE, "name": "Aziz", "password": "kalodka-2026"})
    assert refused.status_code == 403 and refused.json()["detail"]["code"] == "password_login_off"
    assert client.post("/api/v1/account/login", json={"phone": PHONE, "password": "x"}).json()["detail"]["code"] == "password_login_off"
    token = start(client).json()["token"]
    assert real_mode.sent[0][0] == "+998907654321" and "MegaParts" in real_mode.sent[0][1]
    client.post("/api/v1/account/sms/verify", json={"token": token, "code": last_code(real_mode.sent[0][1])})
    assert client.post("/api/v1/account/sms/finish", json={"token": token, "name": "Aziz"}).status_code == 201
    # A new number is confirmed with a code to it; the password way is closed.
    assert client.patch("/api/v1/account", json={"phone": "+998 93 111 22 33", "password": "x"}).json()["detail"]["code"] == "use_sms_code"
    assert start(client, PHONE, purpose="PHONE").json()["detail"]["code"] == "phone_same"
    token = start(client, "+998 93 111 22 33", purpose="PHONE").json()["token"]
    changed = client.post("/api/v1/account/sms/verify", json={"token": token, "code": last_code(real_mode.sent[-1][1])}).json()
    assert changed["account"]["phone"] == "+998931112233" and changed["account"]["phone_verified"] is True


def test_changing_the_phone_needs_a_login_and_a_free_number(client, test_mode) -> None:
    assert start(client, purpose="PHONE").json()["detail"]["code"] == "login_required"
    client.post("/api/v1/account/register", json={"phone": "+998 90 000 00 01", "name": "Other", "password": "kalodka-2026"})
    client.post("/api/v1/account/logout")
    client.post("/api/v1/account/register", json={"phone": PHONE, "name": "Aziz", "password": "kalodka-2026"})
    assert start(client, "+998 90 000 00 01", purpose="PHONE").json()["detail"]["code"] == "phone_taken"


def test_staff_see_the_codes_test_mode_sent(client, test_mode) -> None:
    start(client)
    assert client.get("/api/admin/customers/test-sms").status_code == 401
    admin_login(client)
    listed = client.get("/api/admin/customers/test-sms").json()
    assert listed[0]["phone"] == "+998907654321" and re.search(r"\d{6}", listed[0]["text"])


class FakeResponse(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_eskiz_is_called_the_way_its_documentation_says(monkeypatch) -> None:
    calls = []

    def urlopen(request, timeout):
        fields = dict(pair.split("=", 1) for pair in request.data.decode().split("&"))
        calls.append((request.full_url, fields, request.get_header("Authorization")))
        if request.full_url.endswith("/api/auth/login"):
            return FakeResponse(json.dumps({"message": "token_generated", "data": {"token": f"T{len(calls)}"}}).encode())
        if request.get_header("Authorization") == "Bearer T1":  # the first token has run out
            raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, io.BytesIO(b'{"message":"Expired"}'))
        return FakeResponse(b'{"id": "abc", "message": "Waiting for SMS provider", "status": "waiting"}')

    monkeypatch.setattr(sms.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(EskizSender, "_token", None)
    EskizSender("https://notify.eskiz.uz", "shop@example.uz", "secret", "4546").send("+998907654321", "MegaParts: kirish kodi 123456.")
    urls = [url.removeprefix("https://notify.eskiz.uz") for url, _, _ in calls]
    assert urls == ["/api/auth/login", "/api/message/sms/send", "/api/auth/login", "/api/message/sms/send"]
    assert calls[0][1] == {"email": "shop%40example.uz", "password": "secret"}
    assert calls[3][1]["mobile_phone"] == "998907654321" and calls[3][1]["from"] == "4546"
    assert calls[3][2] == "Bearer T3"
