"""Delivery and self-pickup (app/fulfillment.py, app/delivery_providers.py)."""

import hashlib
import hmac
import json
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app.accounts import hash_password
from app.database import get_session
from app.delivery_providers import MockProvider, NoorProvider, ProviderNotConfigured, use_provider
from app.fulfillment import UZ, delivery_calendar, plan_route
from app.main import app, settings
from app.models import (
    Base,
    CustomerNotification,
    DeliveryClosedDate,
    DeliverySettings,
    DeliveryTimeSlot,
    DeliveryWebhookEvent,
    FulfillmentGroup,
    PickupLocation,
    Product,
    ReservationRequest,
    Supplier,
    SupplierOffer,
)
from tests.conftest import admin_login

BUYER = "buyer-session-1"
SELLER_PASSWORD = "seller-password-1"
SELLER_HASH = hash_password(SELLER_PASSWORD)
# Toyota brake pads from seller A, a BMW oil filter from B, Mercedes headlights from C.
SELLERS = (("A", "Brake pads", "41.311,69.279"), ("B", "Oil filter", "41.326,69.228"),
           ("C", "Headlight", "41.290,69.215"))


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(DeliverySettings(id=1, enabled=True, fee=Decimal(30000), currency="UZS",
                                     min_prep_hours=24, days_ahead=14, weekdays="1234567"))
        for order, (start, end) in enumerate((("10:00", "13:00"), ("13:00", "16:00"), ("16:00", "19:00")), 1):
            session.add(DeliveryTimeSlot(start_time=start, end_time=end, weekdays="1234567", sort_order=order))
        for index, (letter, part, coords) in enumerate(SELLERS, start=1):
            supplier = Supplier(id=index, name=f"Seller {letter}", normalized_name=f"seller {letter.lower()}",
                                phone=f"+99890000000{index}", address=f"Street {letter}",
                                login=f"seller-{letter.lower()}", password_hash=SELLER_HASH)
            session.add(supplier)
            session.add(Product(id=f"P-{letter}", name=part, normalized_name=part.lower(), search_text=part))
            session.add(SupplierOffer(id=index, source_offer_id=f"O-{letter}", supplier_id=index,
                                      product_id=f"P-{letter}", price=Decimal(100000), currency="UZS",
                                      data_status="LIVE", is_active=True))
            if letter != "C":  # seller C has no pickup place set up yet
                lat, lng = coords.split(",")
                session.add(PickupLocation(supplier_id=index, name=f"{letter} warehouse",
                                           address=f"Warehouse {letter}", latitude=Decimal(lat),
                                           longitude=Decimal(lng), is_default=True, is_active=True))
        session.commit()
    return engine


@pytest.fixture
def client(engine):
    factory = sessionmaker(engine, expire_on_commit=False)

    def override_session():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    previous = settings.pilot_mode
    settings.pilot_mode = False
    use_provider(MockProvider())
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        use_provider(None)
        settings.pilot_mode = previous
        app.dependency_overrides.clear()


def items(*letters):
    return [{"product_id": f"P-{letter}", "supplier_offer_id": "ABC".index(letter) + 1, "quantity": 1}
            for letter in letters]


def checkout(client, letters="ABC", **fulfillment):
    details = {"method": "PICKUP", "customer_name": "Aziz Karimov", "phone": "+998 90 123 45 67"}
    details.update(fulfillment)
    return client.post("/api/v1/reservations/basket", json={
        "session_id": BUYER, "items": items(*letters), "fulfillment": details})


def seller_login(client, letter):
    """Log the test client in as seller A, B or C (it stays logged in as that seller)."""
    response = client.post("/api/v1/seller/login", json={"login": f"seller-{letter.lower()}", "password": SELLER_PASSWORD})
    assert response.status_code == 200, response.text


def first_day(client):
    options = client.get("/api/v1/delivery/options", params={"offers": "1,2,3"}).json()
    day = options["days"][0]
    return day["date"], day["slots"][0]["id"]


ADDRESS = {"region": "Toshkent shahri", "district": "Yunusobod", "street": "Amir Temur", "building": "12"}


def order(client, number):
    return client.get(f"/api/v1/orders/{number}", params={"session_id": BUYER}).json()


def test_the_calendar_offers_only_days_couriers_can_come(engine) -> None:
    with Session(engine) as session:
        config = session.get(DeliverySettings, 1)
        config.weekdays = "12345"  # no weekends
        # Tuesday 9:00 in Tashkent; parts need 24 hours.
        now = datetime(2026, 12, 1, 9, 0, tzinfo=UZ)
        session.add(DeliveryClosedDate(day=date(2026, 12, 3), reason="Holiday"))
        days = dict(delivery_calendar(session, now))
        assert date(2026, 12, 1) not in days  # today: not prepared yet
        assert [slot.start_time for slot in days[date(2026, 12, 2)]] == ["10:00", "13:00", "16:00"]
        assert date(2026, 12, 3) not in days  # closed
        assert date(2026, 12, 5) not in days and date(2026, 12, 6) not in days  # weekend
        # At 11:00 the 10:00 window of tomorrow is less than 24 hours away.
        later = dict(delivery_calendar(session, now.replace(hour=11)))
        assert [slot.start_time for slot in later[date(2026, 12, 2)]] == ["13:00", "16:00"]
        config.enabled = False
        assert delivery_calendar(session, now) == []


def test_a_multi_seller_pickup_order_lists_each_place(client) -> None:
    response = checkout(client)
    assert response.status_code == 201, response.text
    number = response.json()["order_number"]
    assert number.startswith("MP-")
    placed = order(client, number)
    assert placed["status"] == "OPEN"
    groups = {group["supplier_name"]: group for group in placed["groups"]}
    assert set(groups) == {"Seller A", "Seller B", "Seller C"}
    assert all(group["method"] == "PICKUP" and group["status"] == "PREPARING" for group in groups.values())
    assert groups["Seller A"]["location"]["name"] == "A warehouse"
    assert [item["name"] for item in groups["Seller B"]["items"]] == ["Oil filter"]
    # No place set up: the seller's own address stands in.
    assert groups["Seller C"]["location"]["from_seller"] is True
    assert groups["Seller C"]["location"]["address"] == "Street C"
    # Only this buyer sees it.
    assert client.get(f"/api/v1/orders/{number}", params={"session_id": "someone-else"}).status_code == 404


def test_delivery_needs_an_address_and_an_open_day(client) -> None:
    day, slot = first_day(client)
    missing = checkout(client, method="DELIVERY", preferred_date=day, time_slot_id=slot)
    assert missing.json()["detail"]["code"] == "address_required"
    past = checkout(client, method="DELIVERY", address=ADDRESS,
                    preferred_date=(date.today() - timedelta(days=1)).isoformat(), time_slot_id=slot)
    assert past.json()["detail"]["code"] == "date_unavailable"
    no_slot = checkout(client, method="DELIVERY", address=ADDRESS, preferred_date=day, time_slot_id=999)
    assert no_slot.json()["detail"]["code"] == "slot_unavailable"
    # Nothing was reserved by the refused attempts.
    assert client.get("/api/v1/reservations", params={"session_id": BUYER}).json() == []


def test_one_order_can_mix_delivery_and_pickup(client) -> None:
    day, slot = first_day(client)
    response = checkout(client, method="PICKUP", seller_methods={"2": "DELIVERY"},
                        address=ADDRESS, preferred_date=day, time_slot_id=slot)
    assert response.status_code == 201, response.text
    placed = order(client, response.json()["order_number"])
    methods = {group["supplier_name"]: group for group in placed["groups"]}
    delivery = methods["Seller B"]
    assert delivery["method"] == "DELIVERY" and methods["Seller A"]["method"] == "PICKUP"
    label = next(window["label"] for entry in client.get("/api/v1/delivery/options").json()["days"]
                 if entry["date"] == day for window in entry["slots"] if window["id"] == slot)
    assert (delivery["preferred_date"], delivery["time_slot_label"]) == (day, label)
    booked = delivery["delivery"]
    assert booked["booked"] is True and booked["tracking_number"].startswith("MK")
    assert Decimal(booked["fee"]) == Decimal(30000)
    assert placed["address"]["district"] == "Yunusobod"
    assert placed["can_change_address"] is True


def test_each_seller_moves_on_alone_and_the_order_completes_last(client, engine) -> None:
    number = checkout(client).json()["order_number"]
    groups = {group["supplier_name"]: group["id"] for group in order(client, number)["groups"]}
    portal_a = "/api/v1/seller-portal"
    seller_login(client, "A")
    ready = client.post(f"{portal_a}/groups/{groups['Seller A']}/status", json={"status": "READY_FOR_PICKUP"})
    assert ready.status_code == 200, ready.text
    assert ready.json()["next_statuses"] == ["COLLECTED", "PICKUP_DELAYED"]
    client.post(f"{portal_a}/groups/{groups['Seller A']}/status", json={"status": "COLLECTED"})
    now = order(client, number)
    statuses = {group["supplier_name"]: group["status"] for group in now["groups"]}
    assert statuses == {"Seller A": "COLLECTED", "Seller B": "PREPARING", "Seller C": "PREPARING"}
    # A partly collected order is not complete.
    assert (now["status"], now["groups_done"]) == ("OPEN", 1)
    with Session(engine) as session:
        reservations = {item.product_id: item for item in session.scalars(select(ReservationRequest))}
        assert (reservations["P-A"].status, reservations["P-A"].outcome) == ("COMPLETED", "HONOURED")
        assert reservations["P-B"].status == "REQUESTED"
        assert session.get(Supplier, 1).reliability_sample == 1
    # The buyer was told.
    notes = client.get("/api/v1/notifications", params={"session_id": BUYER}).json()
    assert [note["status"] for note in notes] == ["COLLECTED", "READY_FOR_PICKUP"]
    for letter in "BC":
        portal = "/api/v1/seller-portal"
        seller_login(client, letter)
        for status in ("READY_FOR_PICKUP", "COLLECTED"):
            client.post(f"{portal}/groups/{groups[f'Seller {letter}']}/status", json={"status": status})
    assert order(client, number)["status"] == "COMPLETED"


def test_sellers_see_and_change_only_their_own_orders(client) -> None:
    number = checkout(client).json()["order_number"]
    groups = {group["supplier_name"]: group["id"] for group in order(client, number)["groups"]}
    assert client.get("/api/v1/seller-portal").status_code == 401
    seller_login(client, "A")
    portal_a = client.get("/api/v1/seller-portal").json()
    assert [group["supplier_name"] for group in portal_a["groups"]] == ["Seller A"]
    assert portal_a["groups"][0]["customer_phone"] == "+998 90 123 45 67"
    other = client.post(f"/api/v1/seller-portal/groups/{groups['Seller B']}/status",
                        json={"status": "READY_FOR_PICKUP"})
    assert other.status_code == 404
    # A seller cannot skip to collected or cancel the buyer's order.
    skip = client.post(f"/api/v1/seller-portal/groups/{groups['Seller A']}/status",
                       json={"status": "COLLECTED"})
    assert skip.status_code == 409


def test_staff_manage_deliveries_only_when_signed_in(client) -> None:
    number = checkout(client).json()["order_number"]
    assert client.get("/api/admin/fulfillment/orders").status_code == 401
    admin_login(client)
    listed = client.get("/api/admin/fulfillment/orders", params={"method": "PICKUP"}).json()
    assert [entry["number"] for entry in listed] == [number]
    group = listed[0]["groups"][0]
    # Staff may correct any step.
    assert client.post(f"/api/admin/fulfillment/groups/{group['id']}/status",
                       json={"status": "COLLECTED", "note": "Collected at the counter"}).status_code == 204
    assert client.get("/api/admin/fulfillment/orders", params={"status": "COLLECTED"}).json()[0]["number"] == number
    schedule = client.get("/api/admin/fulfillment/schedule").json()
    assert schedule["provider"] == "mock" and [slot["start_time"] for slot in schedule["slots"]] == ["10:00", "13:00", "16:00"]


def test_a_courier_service_that_is_down_loses_no_order(client) -> None:
    day, slot = first_day(client)
    use_provider(MockProvider(fail=True))
    response = checkout(client, "A", method="DELIVERY", address=ADDRESS, preferred_date=day, time_slot_id=slot)
    assert response.status_code == 201
    number = response.json()["order_number"]
    group = order(client, number)["groups"][0]
    assert group["delivery"]["booked"] is False and group["status"] == "ORDER_PLACED"
    admin_login(client)
    listed = client.get("/api/admin/fulfillment/orders").json()[0]["groups"][0]
    assert "fail" in listed["delivery_error"]
    use_provider(MockProvider())
    assert client.post(f"/api/admin/fulfillment/groups/{group['id']}/book").status_code == 204
    assert order(client, number)["groups"][0]["delivery"]["booked"] is True


def sign(body: bytes) -> str:
    return hmac.new(settings.mock_webhook_secret.encode(), body, hashlib.sha256).hexdigest()


def test_signed_webhooks_move_a_delivery_on(client, engine) -> None:
    day, slot = first_day(client)
    number = checkout(client, "A", method="DELIVERY", address=ADDRESS, preferred_date=day,
                      time_slot_id=slot).json()["order_number"]
    with Session(engine) as session:
        external = session.scalar(select(FulfillmentGroup)).delivery.external_id
    body = json.dumps({"event_id": "evt-1", "external_id": external, "status": "PICKED_UP"}).encode()
    forged = client.post("/api/v1/delivery/webhooks/mock", content=body, headers={"X-Signature": "0" * 64})
    assert forged.status_code == 401
    assert order(client, number)["groups"][0]["status"] == "ORDER_PLACED"
    ok = client.post("/api/v1/delivery/webhooks/mock", content=body, headers={"X-Signature": sign(body)})
    assert ok.json() == {"status": "ok"}
    again = client.post("/api/v1/delivery/webhooks/mock", content=body, headers={"X-Signature": sign(body)})
    assert again.json() == {"status": "duplicate"}
    placed = order(client, number)
    assert placed["groups"][0]["status"] == "PICKED_UP"
    # A courier has it: too late to cancel or change the address.
    assert placed["groups"][0]["can_cancel"] is False and placed["can_change_address"] is False
    late = client.put(f"/api/v1/orders/{number}/delivery", json={"session_id": BUYER, "address": ADDRESS})
    assert late.status_code == 409
    with Session(engine) as session:
        assert [event.signature_valid for event in session.scalars(select(DeliveryWebhookEvent))] == [False, True]
        assert session.scalar(select(CustomerNotification)).status == "PICKED_UP"


def test_buyers_change_the_address_and_day_or_cancel_a_part(client) -> None:
    options = client.get("/api/v1/delivery/options").json()
    day, other_day = options["days"][0], options["days"][1]
    number = checkout(client, "AB", method="DELIVERY", address=ADDRESS, preferred_date=day["date"],
                      time_slot_id=day["slots"][0]["id"]).json()["order_number"]
    changed = client.put(f"/api/v1/orders/{number}/delivery", json={
        "session_id": BUYER, "address": {**ADDRESS, "street": "Navoiy", "apartment": "4"},
        "preferred_date": other_day["date"], "time_slot_id": other_day["slots"][-1]["id"]}).json()
    assert changed["address"]["street"] == "Navoiy"
    assert all(group["preferred_date"] == other_day["date"] for group in changed["groups"])
    # The new day waits for the courier service to confirm it again.
    assert all(group["delivery"]["confirmed_date"] is None for group in changed["groups"])
    first = changed["groups"][0]["id"]
    after = client.post(f"/api/v1/orders/{number}/cancel", json={"session_id": BUYER, "group_id": first}).json()
    assert [group["status"] for group in after["groups"]] == ["CANCELLED", "ORDER_PLACED"]
    assert after["status"] == "OPEN"
    rest = client.post(f"/api/v1/orders/{number}/cancel", json={"session_id": BUYER}).json()
    assert rest["status"] == "CANCELLED"


def test_cancelling_every_part_of_a_seller_one_by_one_cancels_their_group(client) -> None:
    response = checkout(client, "AB")
    number = response.json()["order_number"]
    reservation = next(item for item in response.json()["reservations"] if item["product_id"] == "P-A")
    client.post(f"/api/v1/reservations/{reservation['id']}/cancel", json={"session_id": BUYER})
    statuses = {group["supplier_name"]: group["status"] for group in order(client, number)["groups"]}
    assert statuses == {"Seller A": "CANCELLED", "Seller B": "PREPARING"}


def test_the_pickup_route_visits_the_nearest_place_first(client) -> None:
    number = checkout(client).json()["order_number"]
    # Standing next to seller B's warehouse.
    route = client.get(f"/api/v1/orders/{number}/route",
                       params={"session_id": BUYER, "lat": 41.327, "lng": 69.229}).json()
    assert [stop["supplier_name"] for stop in route["stops"]] == ["Seller B", "Seller A", "Seller C"]
    assert route["stops"][0]["straight_km"] < 0.5 and route["stops"][2]["straight_km"] is None
    assert route["unplaced"] == 1
    url = route["google_maps_url"]
    assert url.startswith("https://www.google.com/maps/dir/?api=1") and "origin=41.327000,69.229000" in url
    assert "waypoints=41.326000,69.228000|41.311000,69.279000" in url
    assert plan_route([(0.0, 0.0), (0.0, 2.0), (0.0, 1.0)], (0.0, -1.0)) == [0, 2, 1]


def test_noor_makes_no_calls_until_it_is_set_up() -> None:
    previous = settings.noor_api_base_url, settings.noor_api_key
    settings.noor_api_base_url, settings.noor_api_key = "", ""
    try:
        noor = NoorProvider()
        assert noor.configured is False
        with pytest.raises(ProviderNotConfigured):
            noor.create(None)
    finally:
        settings.noor_api_base_url, settings.noor_api_key = previous


def test_staff_set_the_schedule_and_closed_days(client) -> None:
    admin_login(client)
    tomorrow = (datetime.now(UZ).date() + timedelta(days=2)).isoformat()
    saved = client.put("/api/admin/fulfillment/schedule", json={
        "enabled": True, "fee": 25000, "currency": "UZS", "min_prep_hours": 0, "days_ahead": 7,
        "weekdays": "1234567", "slots": [{"start_time": "09:00", "end_time": "12:00"}],
        "closed_dates": [{"day": tomorrow, "reason": "Holiday"}]})
    assert saved.status_code == 200, saved.text
    days = [day["date"] for day in saved.json()["days"]]
    assert tomorrow not in days
    assert {slot["label"] for day in saved.json()["days"] for slot in day["slots"]} == {"09:00–12:00"}
    bad = client.put("/api/admin/fulfillment/schedule", json={
        "fee": 0, "min_prep_hours": 0, "days_ahead": 7, "weekdays": "1234567",
        "slots": [{"start_time": "12:00", "end_time": "09:00"}]})
    assert bad.status_code == 422
