"""Layer 5: from a part number to the parts sellers stock under it or under linked numbers."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app.crossref import find_matches, import_cross_list, linked_matches, save_link, seller_pairs
from app.database import get_session
from app.main import app
from app.models import Base, Brand, CrossRef, MatchCheck, Product, ReferenceNumber
from app.normalization import normalize_code
from tests.conftest import admin_login

OE, ARTICLE = "96273708", "0 986 AB1 234"


def part(session, product_id, brand, origin, *numbers):
    """A part with (number, type[, number brand]) references."""
    product = Product(id=product_id, name=f"Part {product_id}", normalized_name=f"part {product_id.lower()}",
                      brand=brand, origin=origin, search_text=product_id.lower())
    for number, ref_type, *number_brand in numbers:
        product.reference_numbers.append(ReferenceNumber(
            number=number, normalized_number=normalize_code(number), type=ref_type,
            number_brand=number_brand[0] if number_brand else None,
        ))
    session.add(product)
    return product


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        gm, bosch, febi = (Brand(name=name, normalized_name=name.lower()) for name in ("GM", "BOSCH", "FEBI"))
        # The genuine part, and a Bosch part one seller lists with both numbers.
        part(session, "GM-1", gm, "ORIGINAL", (OE, "OE"))
        part(session, "BOSCH-LISTED", bosch, "AFTERMARKET", (OE, "OE"), (ARTICLE, "AFTERMARKET"))
        # Another seller lists the same Bosch part by its article only.
        part(session, "BOSCH-ARTICLE", bosch, "AFTERMARKET", ("0986AB1234", "AFTERMARKET"))
        # The same digits at another brand are another part.
        part(session, "FEBI-SAME-DIGITS", febi, "AFTERMARKET", ("0986AB1234", "AFTERMARKET"))
        # A seller's own code links nothing.
        part(session, "SKU-ONLY", febi, "AFTERMARKET", (OE, "SUPPLIER_SKU"))
        session.commit()
    return engine


@pytest.fixture
def session(engine):
    with Session(engine) as session:
        yield session


def found(session, number, **kwargs):
    return {match.product_id: (match.kind, match.links) for match in
            find_matches(session, {(normalize_code(number), ""): number}, **kwargs)}


def confirm_seller_pair(session) -> None:
    """Staff confirm that the two numbers the first seller listed together are one part."""
    save_link(session, number_a=OE, number_b=ARTICLE, brand_b="Bosch", source="SELLER", status="VERIFIED")
    session.commit()


def test_exact_numbers_then_confirmed_links_with_brand_and_number_together(session) -> None:
    # Two numbers on one seller's part are not a link yet: often they are a left and a right part.
    assert found(session, OE) == {"GM-1": ("ORIGINAL", 0), "BOSCH-LISTED": ("EQUIVALENT", 0)}
    confirm_seller_pair(session)
    # Bosch's article now leads to the part listed by its article only, not Febi's same digits.
    assert found(session, OE) == {
        "GM-1": ("ORIGINAL", 0), "BOSCH-LISTED": ("EQUIVALENT", 0), "BOSCH-ARTICLE": ("EQUIVALENT", 1),
    }
    match = next(m for m in find_matches(session, {(OE, ""): OE}) if m.product_id == "BOSCH-ARTICLE")
    assert (match.path, match.steps[0].source) == ([OE, ARTICLE], "SELLER")


def test_a_newer_number_is_followed_forward_only_and_two_links_at_most(session) -> None:
    gm = session.scalar(select(Brand).where(Brand.name == "GM"))
    part(session, "GM-NEW", gm, "ORIGINAL", ("96273709", "OE"))
    part(session, "GM-NEWEST", gm, "ORIGINAL", ("96273710", "OE"))
    part(session, "GM-NEWER-STILL", gm, "ORIGINAL", ("96273711", "OE"))
    for old, new in ((OE, "96273709"), ("96273709", "96273710"), ("96273710", "96273711")):
        save_link(session, number_a=old, number_b=new, link_type="REPLACEMENT")
    session.commit()
    result = found(session, OE)
    assert (result["GM-NEW"], result["GM-NEWEST"]) == (("NEWER", 1), ("NEWER", 2))
    assert "GM-NEWER-STILL" not in result  # three links: longer chains drift
    assert "GM-1" not in found(session, "96273709")  # the newer number never leads back


def test_staff_reject_a_link_and_mark_a_match_wrong(session) -> None:
    confirm_seller_pair(session)
    save_link(session, number_a=OE, number_b=ARTICLE, brand_b="Bosch", status="REJECTED")
    session.commit()
    assert "BOSCH-ARTICLE" not in found(session, OE)
    session.add(MatchCheck(number=OE, norm=normalize_code(OE), product_id="BOSCH-LISTED", verdict="WRONG"))
    session.commit()
    assert set(found(session, OE)) == {"GM-1"}


def test_cross_lists_are_uploaded(session) -> None:
    csv = b"Brand A;Number A;Brand B;Number B;Type\nGM;96273708;FEBI;12345;\n;;;;\nGM;1;;;\n"
    result = import_cross_list(session, csv, "febi.csv", "staff")
    assert (result["rows"], result["added"], len(result["invalid"])) == (2, 1, 1)
    febi = session.scalar(select(Brand).where(Brand.name == "FEBI"))
    part(session, "FEBI-12345", febi, "AFTERMARKET", ("12345", "AFTERMARKET"))
    session.commit()
    assert found(session, OE)["FEBI-12345"] == ("EQUIVALENT", 1)
    link = session.scalar(select(CrossRef))
    assert (link.source, {link.brand_a_key, link.brand_b_key}, link.status) == ("FILE", {"gm", "febi"}, "ACTIVE")
    # The same link again is not added twice.
    assert import_cross_list(session, csv, "febi.csv", "staff")["already_there"] == 1


@pytest.fixture
def client(engine):
    factory = sessionmaker(engine)

    def override_session():
        with factory() as db:
            yield db

    app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def test_search_finds_the_part_under_its_other_number_after_exact_hits(client, session) -> None:
    confirm_seller_pair(session)
    assert set(linked_matches(session, OE)) == {"BOSCH-ARTICLE"}
    items = client.get("/api/v1/search", params={"q": OE}).json()["items"]
    assert [item["id"] for item in items][-1] == "BOSCH-ARTICLE"
    assert {item["id"] for item in items[:-1]} == {"GM-1", "BOSCH-LISTED", "SKU-ONLY"}
    linked = items[-1]
    assert (linked["match"], linked["match_path"], linked["result_group"]) == ("EQUIVALENT", [OE, ARTICLE], "EXACT")
    assert items[0].get("match") is None  # exact hits need no label


def test_the_part_page_labels_each_match(client, session) -> None:
    confirm_seller_pair(session)
    detail = client.get("/api/v1/products/GM-1").json()
    related = {item["id"]: (item["relation"], item["match"], item["match_links"]) for item in detail["alternatives"]}
    assert related == {"BOSCH-LISTED": ("SAME_NUMBER", "EQUIVALENT", 0), "BOSCH-ARTICLE": ("SAME_NUMBER", "EQUIVALENT", 1)}
    bosch = client.get("/api/v1/products/BOSCH-ARTICLE").json()
    assert {item["id"]: item["match"] for item in bosch["alternatives"]} == {"BOSCH-LISTED": "EQUIVALENT", "GM-1": "ORIGINAL"}


def test_staff_look_up_add_links_and_spot_check(client, engine) -> None:
    assert client.get("/api/admin/crossref/summary").status_code == 401
    admin_login(client)
    lookup = lambda: {item["part"]["id"]: item for item in client.get(
        "/api/admin/crossref/lookup", params={"number": OE}).json()["matches"]}
    assert set(lookup()) == {"GM-1", "BOSCH-LISTED"}
    # The seller's two numbers wait for a decision, with the parts that carry each one alone.
    pairs = client.get("/api/admin/crossref/suggestions").json()
    pair = pairs["pairs"][0]
    assert (pairs["total"], pair["consecutive"]) == (1, False)
    assert {(pair["number_a"], pair["brand_a"]), (pair["number_b"], pair["brand_b"])} == {(ARTICLE, "bosch"), (OE, None)}
    assert [part["id"] for part in pair["together"]] == ["BOSCH-LISTED"]
    assert {part["id"] for part in pair["only_a"] + pair["only_b"]} == {"GM-1", "BOSCH-ARTICLE", "FEBI-SAME-DIGITS"}
    confirmed = client.post("/api/admin/crossref/links", json={
        "number_a": pair["number_a"], "brand_a": pair["brand_a"], "number_b": pair["number_b"], "brand_b": pair["brand_b"],
        "source": "SELLER", "status": "VERIFIED"}).json()
    assert (confirmed["source"], confirmed["status"]) == ("SELLER", "VERIFIED")
    assert client.get("/api/admin/crossref/suggestions").json()["total"] == 0
    article = lookup()["BOSCH-ARTICLE"]
    assert (article["kind"], article["links"], article["steps"][0]["link_id"]) == ("EQUIVALENT", 1, confirmed["id"])
    # Rejecting the link stops it being followed.
    assert client.patch(f"/api/admin/crossref/links/{confirmed['id']}", json={"status": "REJECTED"}).json()["status"] == "REJECTED"
    assert "BOSCH-ARTICLE" not in lookup()
    # A spot check: WRONG hides the part for this number.
    assert client.post("/api/admin/crossref/checks", json={
        "number": OE, "product_id": "BOSCH-LISTED", "verdict": "WRONG", "kind": "EQUIVALENT"}).status_code == 200
    after = client.get("/api/admin/crossref/lookup", params={"number": OE}).json()
    assert [item["part"]["id"] for item in after["matches"]] == ["GM-1"]
    assert [item["id"] for item in after["marked_wrong"]] == ["BOSCH-LISTED"]
    summary = client.get("/api/admin/crossref/summary").json()
    assert (summary["checks"], summary["links"]["SELLER"]) == ({"ok": 0, "wrong": 1, "goal": 200}, {"REJECTED": 1})
    assert client.delete("/api/admin/crossref/checks", params={"number": OE, "product_id": "BOSCH-LISTED"}).json() == {"removed": True}
    # Unchecked matches to spot-check: an OE number shared by several sellers' parts.
    sample = client.get("/api/admin/crossref/sample", params={"size": 3}).json()
    assert [(item["number"], [m["part"]["id"] for m in item["matches"]]) for item in sample] == [(OE, ["BOSCH-LISTED"])]


def test_left_and_right_numbers_on_one_part_are_flagged_and_never_followed(session) -> None:
    gm = session.scalar(select(Brand).where(Brand.name == "GM"))
    # A seller lists a left and a right tie rod end on one row.
    part(session, "TIE-ROD-PAIR", gm, "AFTERMARKET", ("94583708", "OE"), ("94583709", "OE"))
    part(session, "TIE-ROD-RIGHT", gm, "ORIGINAL", ("94583709", "OE"))
    session.commit()
    assert set(found(session, "94583708")) == {"TIE-ROD-PAIR"}
    pairs = [(pair["number_a"], pair["number_b"], pair["consecutive"]) for pair in seller_pairs(session)]
    assert pairs == [(ARTICLE, OE, False), ("94583708", "94583709", True)]
