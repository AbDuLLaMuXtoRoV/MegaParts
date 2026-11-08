"""Layer 6: four names per part type, reviewed by a native speaker, and the words customers type."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app.config import get_settings
from app.database import get_session
from app.main import app
from app.models import (
    Base,
    Category,
    Product,
    RawSupplierProduct,
    SearchAlias,
    Supplier,
    SupplierOffer,
)
from app.normalization import normalize_text, uzbek_cyrillic
from app.part_types import ensure_standard_part_types
from tests.conftest import admin_login

settings = get_settings()


def test_uzbek_latin_becomes_cyrillic() -> None:
    assert uzbek_cyrillic("Yoqilg‘i filtri") == "Ёқилғи филтри"
    assert uzbek_cyrillic("Old o‘ng amortizator") == "Олд ўнг амортизатор"
    assert uzbek_cyrillic("Elektr jihozlari") == "Электр жиҳозлари"
    assert uzbek_cyrillic("Ta’mirlash to‘plami") == "Таъмирлаш тўплами"
    # Codes and abbreviations stay Latin.
    assert uzbek_cyrillic("ABS datchigi M274 2.0") == "ABS датчиги M274 2.0"


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        ensure_standard_part_types(session)
        supplier = Supplier(name="Seller", normalized_name="seller")
        session.add(supplier)
        for product_id, category_id, raw in (
            ("PAD-1", "CAT-BRK-PAD", "KALODKA OLDI NEXIA"), ("PAD-2", "CAT-BRK-PAD", "KALODKA OLDI NEXIA"),
            ("PAD-3", "CAT-BRK-PAD", "TORMOZ KOLODKA"), ("FILTER-1", "CAT-FLT-OIL", "MOY FILTR"),
        ):
            product = Product(id=product_id, name=f"Part {product_id}", normalized_name=normalize_text(f"part {product_id}"),
                              category_id=category_id, search_text=product_id.lower())
            product.raw_supplier_products.append(RawSupplierProduct(supplier=supplier, raw_name=raw, source_raw_id=f"RAW-{product_id}"))
            product.supplier_offers.append(SupplierOffer(supplier=supplier, is_active=True, source_offer_id=f"O-{product_id}"))
            session.add(product)
        session.commit()
    return engine


@pytest.fixture
def client(engine):
    factory = sessionmaker(engine)

    def override_session():
        with factory() as db:
            yield db

    previous = settings.pilot_mode
    settings.pilot_mode = False
    app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        settings.pilot_mode = previous
        app.dependency_overrides.clear()


def search(client, query: str) -> set[str]:
    return {item["id"] for item in client.get("/api/v1/search", params={"q": query}).json()["items"]}


def test_every_type_gets_a_cyrillic_name_marked_unreviewed(engine) -> None:
    with Session(engine) as session:
        pads = session.get(Category, "CAT-BRK-PAD")
        assert (pads.name_uz_cyrl, pads.names_reviewed_at) == (uzbek_cyrillic(pads.name_uz), None)
        assert session.scalar(select(Category).where(Category.name_uz_cyrl.is_(None))) is None


def test_types_customers_meet_most_come_first_with_how_sellers_write_them(client) -> None:
    assert client.get("/api/admin/part-names").status_code == 401
    admin_login(client)
    data = client.get("/api/admin/part-names").json()
    first, second = data["types"][:2]
    assert (first["id"], first["offers"], first["parts"]) == ("CAT-BRK-PAD", 3, 3)
    assert first["seller_words"] == ["KALODKA OLDI NEXIA", "TORMOZ KOLODKA"]
    assert second["id"] == "CAT-FLT-OIL"
    assert (data["reviewed"], data["total"] > 100) == (0, True)
    # Groups come after every part type.
    assert not any(item["is_group"] for item in data["types"][:data["total"]])


def test_a_reviewer_saves_four_names_and_search_follows(client, engine) -> None:
    admin_login(client)
    # A word only the reviewed Cyrillic name has ("ёстиқча", pad) finds nothing before.
    assert search(client, "ёстиқча") == set()
    saved = client.put("/api/admin/part-names/CAT-BRK-PAD", json={
        "name_uz": "Tormoz kolodkalari", "name_uz_cyrl": "Тормоз колодкалари (ёстиқча)", "name_ru": "Тормозные колодки",
        "name_en": "Brake pads", "reviewed": True,
    }).json()
    assert (saved["name_uz_cyrl"], saved["reviewed_by"]) == ("Тормоз колодкалари (ёстиқча)", settings.admin_username)
    # The new Cyrillic name finds the type's parts at once.
    assert search(client, "ёстиқча") == {"PAD-1", "PAD-2", "PAD-3"}
    assert client.get("/api/admin/part-names").json()["reviewed"] == 1
    # Saving without the tick marks the names unreviewed again; an empty Cyrillic name is refilled.
    unticked = client.put("/api/admin/part-names/CAT-BRK-PAD", json={"name_uz": "Tormoz kolodkalari", "name_uz_cyrl": " "}).json()
    assert (unticked["reviewed_at"], unticked["name_uz_cyrl"]) == (None, "Тормоз колодкалари")


def test_search_words_lead_to_the_type_and_follow_a_rename(client, engine) -> None:
    admin_login(client)
    assert search(client, "plumbus") == set()
    word = client.post("/api/admin/part-names/CAT-BRK-PAD/words", json={"word": "plumbus"})
    assert word.status_code == 201
    assert search(client, "plumbus") == {"PAD-1", "PAD-2", "PAD-3"}
    assert client.post("/api/admin/part-names/CAT-FLT-OIL/words", json={"word": "Plumbus"}).status_code == 409
    renamed = client.put("/api/admin/part-names/CAT-BRK-PAD", json={"name_uz": "Kolodkalar"}).json()
    assert [item["word"] for item in renamed["search_words"]] == ["plumbus"]
    with Session(engine) as session:
        assert session.scalar(select(SearchAlias.canonical)) == "Kolodkalar"
    assert search(client, "plumbus") == {"PAD-1", "PAD-2", "PAD-3"}
    assert client.delete(f"/api/admin/part-names/words/{word.json()['id']}").status_code == 204
    assert search(client, "plumbus") == set()
