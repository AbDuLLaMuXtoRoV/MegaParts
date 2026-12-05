"""The seller panel and the owner's control panel (app/panels.py)."""

from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import OfferChange, Product, Supplier, SupplierOffer
from tests import test_fulfillment
from tests.conftest import admin_login
from tests.test_fulfillment import checkout, order, seller_login

# The delivery tests' database (three sellers, one product each) and client.
engine = test_fulfillment.engine
client = test_fulfillment.client



def summary(client, letter, **params):
    seller_login(client, letter)
    response = client.get("/api/v1/seller-portal/summary", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_a_seller_sees_only_their_own_sales_and_products(client) -> None:
    assert checkout(client, "AB").status_code == 201
    mine = summary(client, "A")
    assert mine["shop"]["name"] == "Seller A"
    assert mine["totals"]["orders"] == 1 and mine["totals"]["items"] == 1
    assert mine["totals"]["amounts"] == {"UZS": "100000.00"}
    assert mine["open_orders"] == 1
    assert mine["daily"][-1]["orders"] == 1 and len(mine["daily"]) == 30
    assert [row["product_id"] for row in mine["top_products"]] == ["P-A"]
    seller_login(client, "A")
    products = client.get("/api/v1/seller-portal/products").json()
    assert [row["product_id"] for row in products["items"]] == ["P-A"]
    # Seller C sold nothing and has nothing open.
    other = summary(client, "C")
    assert other["totals"]["orders"] == 0 and other["open_orders"] == 0


def test_a_seller_changes_price_and_stock_and_it_is_logged(client, engine) -> None:
    seller_login(client, "A")
    url = "/api/v1/seller-portal/products/1"
    response = client.patch(url, json={"price": 95000, "stock_qty": 4})
    assert response.status_code == 200, response.text
    row = response.json()
    assert Decimal(row["price"]) == 95000 and row["stock_qty"] == 4 and row["updated_at"]
    # Out of stock, then hidden from the site.
    assert client.patch(url, json={"stock_qty": 0}).json()["stock_qty"] == 0
    listed = client.get("/api/v1/seller-portal/products", params={"state": "out"}).json()
    assert listed["counts"]["out"] == 1 and listed["items"][0]["offer_id"] == 1
    assert client.patch(url, json={"is_active": False}).json()["is_active"] is False
    assert client.get("/api/v1/products/P-A").json().get("offers", []) == []
    # Back to "available, quantity not given".
    assert client.patch(url, json={"is_active": True, "clear_stock": True}).json()["stock_qty"] is None
    with Session(engine) as session:
        log = session.scalars(select(OfferChange).order_by(OfferChange.id)).all()
        assert [(c.field, c.old_value, c.new_value, c.actor) for c in log] == [
            ("price", "100000", "95000", "SELLER"), ("stock_qty", None, "4", "SELLER"),
            ("stock_qty", "4", "0", "SELLER"), ("is_active", "True", "False", "SELLER"),
            ("stock_qty", "0", None, "SELLER"), ("is_active", "False", "True", "SELLER"),
        ]
    # Bad values are refused.
    assert client.patch(url, json={"price": 0}).status_code == 422
    assert client.patch(url, json={"stock_qty": -1}).status_code == 422


def test_a_seller_cannot_touch_another_sellers_product(client, engine) -> None:
    seller_login(client, "A")
    # Offer 2 is seller B's.
    assert client.patch("/api/v1/seller-portal/products/2", json={"price": 1}).status_code == 404
    with Session(engine) as session:
        assert session.get(SupplierOffer, 2).price == 100000
        assert session.scalar(select(OfferChange)) is None


def test_orders_keep_the_price_they_were_sent_at(client) -> None:
    seller_login(client, "A")
    number = checkout(client, "A").json()["order_number"]
    client.patch("/api/v1/seller-portal/products/1", json={"price": 150000})
    placed = order(client, number)
    assert Decimal(placed["groups"][0]["items"][0]["price"]) == 100000
    assert summary(client, "A")["totals"]["amounts"] == {"UZS": "100000.00"}


def test_showing_a_product_again_is_refused_when_a_newer_one_is_on_sale(client, engine) -> None:
    seller_login(client, "A")
    with Session(engine) as session:
        old = session.get(SupplierOffer, 1)
        old.normalized_supplier_sku = "abc1"
        old.is_active = False
        session.add(SupplierOffer(id=10, source_offer_id="O-A2", supplier_id=1, product_id="P-A",
                                  normalized_supplier_sku="abc1", price=Decimal(90000),
                                  currency="UZS", is_active=True))
        session.commit()
    response = client.patch("/api/v1/seller-portal/products/1", json={"is_active": True})
    assert response.status_code == 409


def test_the_control_panel_needs_a_staff_login(client) -> None:
    for url in ("/api/admin/panel/overview", "/api/admin/panel/sellers", "/api/admin/panel/products",
                "/api/admin/panel/changes"):
        assert client.get(url).status_code == 401
    assert client.get("/admin/panel", follow_redirects=False).status_code in (303, 307, 401)


def test_the_owner_sees_the_whole_business(client, engine) -> None:
    seller_login(client, "A")
    admin_login(client)
    checkout(client, "AB")
    client.patch("/api/v1/seller-portal/products/1", json={"stock_qty": 0})
    overview = client.get("/api/admin/panel/overview", params={"days": 7}).json()
    assert overview["totals"]["orders"] == 2  # one per seller
    assert overview["totals"]["amounts"] == {"UZS": "200000.00"}
    assert overview["open_orders"] == 2 and len(overview["daily"]) == 7
    assert overview["sellers"] == {"all": 3, "active": 3, "verified": 0}
    assert overview["products"]["out"] == 1
    assert overview["recent_changes"][0]["supplier_name"] == "Seller A"
    sellers = {row["name"]: row for row in client.get("/api/admin/panel/sellers").json()}
    assert sellers["Seller A"]["products"]["out"] == 1 and sellers["Seller A"]["open_orders"] == 1
    assert sellers["Seller C"]["totals"]["orders"] == 0
    # The owner can filter by seller and edit any product; staff edits are logged as STAFF.
    page = client.get("/api/admin/panel/products", params={"supplier_id": 2}).json()
    assert [row["supplier_name"] for row in page["items"]] == ["Seller B"]
    assert client.patch("/api/admin/panel/products/2", json={"price": 80000}).status_code == 200
    log = client.get("/api/admin/panel/changes", params={"supplier_id": 2}).json()
    assert [(c["field"], c["actor"]) for c in log] == [("price", "STAFF")]


@pytest.mark.parametrize("query", ["Brake", "brake pads"])
def test_product_search_matches_names(client, engine, query) -> None:
    seller_login(client, "A")
    with Session(engine) as session:
        assert session.get(Product, "P-A") is not None
    page = client.get("/api/v1/seller-portal/products", params={"q": query}).json()
    assert page["total"] == 1


def test_sellers_log_in_with_a_password_staff_give_them(client, engine) -> None:
    # Nothing works without logging in.
    for url in ("/api/v1/seller-portal", "/api/v1/seller-portal/summary", "/api/v1/seller-portal/products"):
        assert client.get(url).status_code == 401
    assert client.patch("/api/v1/seller-portal/products/1", json={"price": 1}).status_code == 401
    # Old private links lead to the login page.
    old = client.get("/seller/token-for-seller-A-0123456789", follow_redirects=False)
    assert old.status_code == 303 and old.headers["location"] == "/seller"
    # Staff create the login: a temporary password, shown once.
    assert client.post("/api/admin/panel/sellers/3/login", json={"login": "seller-c-new"}).status_code == 401
    admin_login(client)
    assert client.post("/api/admin/panel/sellers/3/login", json={"login": "seller-a"}).status_code == 409
    assert client.post("/api/admin/panel/sellers/3/login", json={"login": "Bad login!"}).status_code == 422
    made = client.post("/api/admin/panel/sellers/3/login", json={"login": "Seller-C-New"}).json()
    assert made["login"] == "seller-c-new" and len(made["temporary_password"]) == 10
    row = {r["name"]: r for r in client.get("/api/admin/panel/sellers").json()}["Seller C"]
    assert row["login"] == "seller-c-new" and row["can_log_in"] is True and row["last_login_at"] is None
    # Wrong password, then the temporary one: the panel stays shut until a new password is chosen.
    wrong = client.post("/api/v1/seller/login", json={"login": "seller-c-new", "password": "nope-nope"})
    assert wrong.status_code == 401
    me = client.post("/api/v1/seller/login", json={"login": "SELLER-C-NEW", "password": made["temporary_password"]}).json()
    assert me == {"name": "Seller C", "login": "seller-c-new", "must_change_password": True}
    blocked = client.get("/api/v1/seller-portal/summary")
    assert blocked.status_code == 403 and blocked.json()["detail"]["code"] == "change_password"
    short = client.post("/api/v1/seller/password", json={"current_password": made["temporary_password"], "new_password": "short"})
    assert short.status_code == 422
    changed = client.post("/api/v1/seller/password", json={"current_password": made["temporary_password"],
                                                            "new_password": "my-own-password"})
    assert changed.status_code == 200 and changed.json()["must_change_password"] is False
    assert client.get("/api/v1/seller-portal/summary").json()["shop"]["name"] == "Seller C"
    # A reset from staff ends the seller's open login.
    client.post("/api/admin/panel/sellers/3/login", json={})
    assert client.get("/api/v1/seller-portal/summary").status_code == 401
    # Switching the login off: the password no longer works.
    client.delete("/api/admin/panel/sellers/3/login")
    assert client.post("/api/v1/seller/login", json={"login": "seller-c-new", "password": "my-own-password"}).status_code == 401
    with Session(engine) as session:
        assert session.get(Supplier, 3).password_hash is None


def test_logging_out_ends_the_seller_session(client) -> None:
    seller_login(client, "A")
    assert client.get("/api/v1/seller/me").json()["login"] == "seller-a"
    client.post("/api/v1/seller/logout")
    assert client.get("/api/v1/seller-portal/summary").status_code == 401
