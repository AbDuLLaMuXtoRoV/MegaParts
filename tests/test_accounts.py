# ruff: noqa: F811 -- pytest fixtures shared from test_fulfillment are used as parameters
"""Customer accounts (app/accounts.py)."""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.testclient import TestClient

from app import accounts
from app.accounts import COOKIE, normalize_phone
from app.main import app
from app.models import Customer
from tests.conftest import admin_login
from tests.test_fulfillment import BUYER, checkout, client, engine  # noqa: F401 (fixtures)

PASSWORD = "kalodka-2026"


@pytest.fixture(autouse=True)
def fresh_throttle():
    accounts.phone_throttle._failures.clear()
    accounts.address_throttle._failures.clear()
    yield


def register(client, phone="+998 90 123 45 67", name="Aziz", password=PASSWORD, session_id=None):
    return client.post("/api/v1/account/register", json={
        "phone": phone, "name": name, "password": password, "session_id": session_id})


def test_phone_numbers_are_read_the_way_people_write_them() -> None:
    for written in ("+998 90 123 45 67", "998901234567", "90 123-45-67", "(90) 123 45 67", "+998(90)1234567"):
        assert normalize_phone(written) == "+998901234567"
    assert normalize_phone("+7 916 123 45 67") == "+79161234567"
    assert normalize_phone("12345") is None and normalize_phone("+998 90 123") is None


def test_signing_up_needs_a_real_phone_a_name_and_a_long_password(client, engine) -> None:
    assert register(client, phone="123").json()["detail"]["code"] == "phone_invalid"
    assert register(client, password="short").json()["detail"]["code"] == "password_short"
    made = register(client)
    assert made.status_code == 201
    assert made.json()["phone"] == "+998901234567" and made.json()["phone_verified"] is False
    assert client.cookies.get(COOKIE)
    assert client.get("/api/v1/account").json()["name"] == "Aziz"
    assert client.get("/api/v1/account/session").json()["account"]["phone"] == "+998901234567"
    assert register(client, phone="90 123 45 67").json()["detail"]["code"] == "phone_taken"
    with Session(engine) as session:
        stored = session.scalar(select(Customer)).password_hash
        assert stored.startswith("scrypt$") and PASSWORD not in stored


def test_wrong_passwords_are_refused_then_throttled(client) -> None:
    register(client)
    client.post("/api/v1/account/logout")
    assert client.get("/api/v1/account").status_code == 401
    for _ in range(5):
        wrong = client.post("/api/v1/account/login", json={"phone": "901234567", "password": "nope-nope-nope"})
        assert wrong.json()["detail"]["code"] == "wrong_login"
    # Even the right password waits now.
    locked = client.post("/api/v1/account/login", json={"phone": "901234567", "password": PASSWORD})
    assert locked.status_code == 429 and locked.headers["Retry-After"]
    # An unknown phone gets the same answer as a wrong password.
    accounts.phone_throttle._failures.clear()
    accounts.address_throttle._failures.clear()
    unknown = client.post("/api/v1/account/login", json={"phone": "+998 99 000 00 00", "password": PASSWORD})
    assert unknown.json()["detail"]["code"] == "wrong_login"


def test_orders_made_before_logging_in_follow_the_account_to_other_devices(client) -> None:
    number = checkout(client, "A").json()["order_number"]
    reserved = client.get("/api/v1/reservations", params={"session_id": BUYER}).json()
    assert len(reserved) == 1
    register(client, session_id=BUYER)
    # A phone with its own browser session, logged in to the same account.
    with TestClient(app) as phone:
        assert phone.get("/api/v1/orders", params={"session_id": "phone-session-1"}).json() == []
        phone.post("/api/v1/account/login", json={"phone": "+998901234567", "password": PASSWORD})
        orders = phone.get("/api/v1/orders", params={"session_id": "phone-session-1"}).json()
        assert [order["number"] for order in orders] == [number]
        detail = phone.get(f"/api/v1/orders/{number}", params={"session_id": "phone-session-1"})
        assert detail.status_code == 200
        assert len(phone.get("/api/v1/reservations", params={"session_id": "phone-session-1"}).json()) == 1
        # An order placed on the phone is the account's too.
        second = phone.post("/api/v1/reservations/basket", json={
            "session_id": "phone-session-1",
            "items": [{"product_id": "P-B", "supplier_offer_id": 2, "quantity": 1}],
            "fulfillment": {"method": "PICKUP", "customer_name": "Aziz", "phone": "+998901234567"}})
        assert second.status_code == 201
    mine = client.get("/api/v1/orders", params={"session_id": BUYER}).json()
    assert len(mine) == 2
    # Someone else, on another browser, sees nothing.
    with TestClient(app) as stranger:
        assert stranger.get(f"/api/v1/orders/{number}", params={"session_id": "stranger-session"}).status_code == 404


def test_logging_out_everywhere_and_password_changes_end_old_logins(client) -> None:
    register(client)
    old = client.cookies.get(COOKIE)
    with TestClient(app) as other:
        other.cookies.set(COOKIE, old)
        assert other.get("/api/v1/account").status_code == 200
        wrong = client.post("/api/v1/account/password", json={"current": "not-it-at-all", "new": "another-pass-1"})
        assert wrong.status_code == 403
        assert client.post("/api/v1/account/password", json={"current": PASSWORD, "new": "another-pass-1"}).status_code == 204
        # This device stays logged in; the other one is out.
        assert client.get("/api/v1/account").status_code == 200
        assert other.get("/api/v1/account").status_code == 401
    client.post("/api/v1/account/logout-all")
    assert client.get("/api/v1/account").status_code == 401
    assert client.post("/api/v1/account/login", json={"phone": "+998901234567", "password": "another-pass-1"}).status_code == 200


def test_saved_addresses_cars_and_favourite_sellers(client) -> None:
    register(client)
    home = {"label": "Uy", "region": "Toshkent shahri", "district": "Yunusobod", "street": "Amir Temur", "building": "12"}
    work = {**home, "label": "Ish", "street": "Navoiy", "building": "3", "is_default": True}
    account = client.post("/api/v1/account/addresses", json=home).json()
    assert account["addresses"][0]["is_default"] is True  # the first one
    account = client.post("/api/v1/account/addresses", json=work).json()
    assert [address["label"] for address in account["addresses"]] == ["Ish", "Uy"]
    # The same address again updates it instead of adding a copy.
    assert len(client.post("/api/v1/account/addresses", json={**home, "apartment": None}).json()["addresses"]) == 2
    first = account["addresses"][0]["id"]
    account = client.delete(f"/api/v1/account/addresses/{first}").json()
    assert [(address["label"], address["is_default"]) for address in account["addresses"]] == [("Uy", True)]
    saved = client.put("/api/v1/account/preferences", json={
        "garage": [{"make": "Daewoo", "model": "Nexia", "vehicle_id": "V-00002"}], "favourite_sellers": [3, 1, 3]}).json()
    assert saved["garage"] == [{"make": "Daewoo", "model": "Nexia", "vehicle_id": "V-00002"}]
    assert saved["favourite_sellers"] == [3, 1]
    # Another account cannot touch these addresses.
    with TestClient(app) as other:
        register(other, phone="+998 91 111 11 11", name="Bobur")
        address = account["addresses"][0]["id"]
        assert other.delete(f"/api/v1/account/addresses/{address}").status_code == 404


def test_changing_the_phone_needs_the_password(client) -> None:
    register(client)
    refused = client.patch("/api/v1/account", json={"phone": "+998 93 222 22 22"})
    assert refused.json()["detail"]["code"] == "password_wrong"
    changed = client.patch("/api/v1/account", json={"phone": "+998 93 222 22 22", "password": PASSWORD, "name": "Aziz K."})
    assert (changed.json()["phone"], changed.json()["name"]) == ("+998932222222", "Aziz K.")


def test_staff_reset_a_forgotten_password(client) -> None:
    register(client)
    with TestClient(app) as staff:
        assert staff.get("/api/admin/customers").status_code == 401
        admin_login(staff)
        found = staff.get("/api/admin/customers", params={"q": "1234"}).json()
        assert [(entry["name"], entry["phone"]) for entry in found] == [("Aziz", "+998901234567")]
        temporary = staff.post(f"/api/admin/customers/{found[0]['id']}/reset-password").json()["temporary_password"]
    assert client.get("/api/v1/account").status_code == 401  # every old login ends
    logged = client.post("/api/v1/account/login", json={"phone": "+998901234567", "password": temporary})
    assert logged.status_code == 200
