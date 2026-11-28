"""The OEM check: a parts catalogue file confirms sellers' OEM codes (app/oem_reference.py)."""

from datetime import UTC, datetime, timedelta
from io import BytesIO

import pytest
from openpyxl import Workbook
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app.database import get_session
from app.main import app, settings
from app.models import (
    Base,
    CatalogReviewItem,
    OemReferencePart,
    Product,
    ReferenceNumber,
    Vehicle,
)
from app.normalization import normalize_text
from app.oem_reference import category_of, check_catalogue, compatible, load_catalogue
from app.part_types import ensure_standard_part_types
from app.price_list_import import import_price_list, supplier_by_name
from app.search import search_products

RECEIVED = datetime.now(UTC) - timedelta(days=1)
OE_COLUMN = "Chevrolet / GM / Daewoo / Ravon OE codes"
MATIZ = "I Hatchback (M100, M150) 0.8 Petrol (52 hp F8CV, 1998-2026)"
NEXIA = "I Saloon (N100) 1.5 Petrol (75 hp G15MF, 1995-1997)"


def workbook(sheets: dict[str, list[list]]) -> bytes:
    book = Workbook()
    book.remove(book.active)
    for title, rows in sheets.items():
        sheet = book.create_sheet(title)
        for row in rows:
            sheet.append(row)
    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()


# A small catalogue in the file's layout: parts, their OE codes, and the engine versions they
# fit in one column per model.
CATALOGUE = workbook({"Parts": [
    ["Part ID", "Part type", "Brand", "Article no.", OE_COLUMN,
     "Other makes' OE codes (cross-reference)", "Daewoo Matiz", "Daewoo Nexia", "Chevrolet Lacetti"],
    ["1", "Brake pad set", "BOSCH", "0 986 424 512", "96273708, 96273709", "", MATIZ, "", ""],
    ["2", "Brake pad set", "TEXTAR", "2572201", "96273708", "", f"Van 0.8 Petrol | {MATIZ}", "", ""],
    # A set of discs and pads is not the pads: never compared, never an analog.
    ["3", "Brake discs and pads set", "RIDEX", "3405B1969", "96273708", "", MATIZ, "", ""],
    ["4", "Wheel Brake Cylinder", "TRW", "BWD123", "96518606", "", "", NEXIA, ""],
    ["5", "Brake pad set", "STARK", "SKBP-1", "SGM), DAEWOO", "", MATIZ, "", ""],
    ["6", "Clutch kit", "LUK", "620 1234", "96518531", "", MATIZ, "", ""],
    ["7", "Shock absorber", "KYB", "333", "96999990", "", "", "",
     "Estate (J200) 1.6 Petrol (109 hp LXT, 2005-2026)"],
    # Collecting left a maker before a code and a count after one.
    ["8", "Brake pad set", "VALEO", "301", "SGM) (95025848, 94535242(x10)", "", "", "", ""],
    # A stray bracket in autodoc's maker label put the Chevrolet code among other makes.
    ["9", "Anti-roll bar link", "TRW", "JTS7579", None,
     "BUICK, BUICK SGM), CHEVROLET, DAEWOO, HOLDEN (96561754; KIA 0K2A5-34150", "", "", ""],
]})


def seller_list(*rows: list) -> bytes:
    return workbook({"Sheet": [["Наименование", "Модел", "Бренд", "Ед изм"], *rows]})


@pytest.fixture
def engine(tmp_path):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    path = tmp_path / "catalogue.xlsx"
    path.write_bytes(CATALOGUE)
    with Session(engine) as session:
        for vehicle_id, make, model, generation in (
            ("V-00002", "Daewoo", "Nexia", "N100 · 1.5 SOHC 8V"),
            ("V-00004", "Daewoo", "Nexia", "N150 · 1.5 SOHC 8V"),
            ("V-00008", "Daewoo", "Matiz", "M100/M150 · 0.8 MT"),
            ("V-00017", "Chevrolet", "Lacetti", "J200 · 1.6"),
        ):
            session.add(Vehicle(id=vehicle_id, make=make, model=model, generation=generation,
                                normalized_text=normalize_text(f"{make} {model} {generation}")))
        session.commit()
    engine.catalogue = path
    return engine


def test_the_file_is_read_into_our_part_types_and_cars(engine) -> None:
    assert category_of("Brake pad set") == "CAT-BRK-PAD"
    assert category_of("Wheel Brake Cylinder") == "CAT-BRK-WCYL"
    assert category_of("Trailing arm / Suspension arm bush") == "CAT-SUS-BUSH"
    assert category_of("Air conditioning compressor") == "CAT-COOL-AC"
    assert category_of("Brake discs and pads set") is None
    # Sellers call rear pads and shoes by one name; a radiator fan cools the A/C condenser too.
    assert compatible("CAT-BRK-PAD", "CAT-BRK-SHOE")
    assert compatible("CAT-COOL-ACP", "CAT-COOL-FAN")
    assert not compatible("CAT-COOL-TANK", "CAT-BRK-WCYL")
    # A part named after the part it belongs to is still itself.
    assert category_of("Timing chain tensioner") == "CAT-ENG-TTEN"
    assert category_of("Gasket, water pump") == "CAT-ENG-GSK"
    assert category_of("Mounting, shock absorbers") == "CAT-SUS-MOUNT"
    assert category_of("Clamp Set, exhaust system") == "CAT-EXH-GSK"  # not a lamp
    assert category_of("Petrol pump") == "CAT-FUEL-PUMP"
    assert category_of("Brake pad wear sensor") is None

    with Session(engine) as session:
        summary = load_catalogue(session, engine.catalogue)
        # Part 5 lists no real code ("SGM)", "DAEWOO" are left over from collecting).
        assert summary["parts"] == 8
        parts = {part.id: part for part in session.scalars(select(OemReferencePart))}
        assert "5" not in parts
        assert sorted(code.normalized_code for code in parts["8"].codes) == ["94535242", "95025848"]
        assert [code.code for code in parts["9"].codes] == ["96561754"]
        assert parts["2"].cars == ["Daewoo|Matiz|0.8"]
        # An estate is not the Lacetti sold here: its parts get no car.
        assert parts["7"].cars == []
        assert sorted(code.normalized_code for code in parts["1"].codes) == ["96273708", "96273709"]


def test_a_confirmed_code_is_marked_and_brings_cars_and_analogs(engine) -> None:
    with Session(engine) as session:
        load_catalogue(session, engine.catalogue)
        seller = supplier_by_name(session, "BOS-KOS")
        result = import_price_list(session, seller, seller_list(["KALODKA OLDI 96273708", "", "BOSKOS", "KOMP"]),
                                   "list.xlsx", RECEIVED)
        assert (result.oem_confirmed, result.oem_held) == (1, 0)
        pads = session.scalar(select(Product).where(Product.article_number == "96273708"))
        numbers = {ref.number: ref for ref in pads.reference_numbers}
        assert numbers["96273708"].verified and numbers["96273708"].verified_by == "AUTODOC"
        analogs = {(ref.number_brand.name, ref.number) for ref in pads.reference_numbers
                   if ref.number_brand_id is not None}
        assert analogs == {("BOSCH", "0 986 424 512"), ("TEXTAR", "2572201")}
        # The seller named no car; the file's parts agree on the Matiz.
        assert [(fit.vehicle_id, fit.fitment_source) for fit in pads.fitments] == [("V-00008", "TECDOC")]
        session.commit()
        # Buyers find it by another brand's article too.
        assert pads.id in [item.id for item in search_products(session, "2572201").items]
        pads_id = pads.id

    factory = sessionmaker(engine, expire_on_commit=False)

    def override_session():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    previous = settings.pilot_mode
    settings.pilot_mode = False
    try:
        with TestClient(app) as client:
            detail = client.get(f"{settings.api_prefix}/products/{pads_id}").json()
    finally:
        settings.pilot_mode = previous
        app.dependency_overrides.clear()
    shown = {ref["number"]: ref for ref in detail["reference_numbers"]}
    assert shown["96273708"]["verified"] is True and shown["96273708"]["brand"] is None
    assert shown["2572201"]["brand"] == "TEXTAR"


def test_a_wrong_code_holds_a_new_part_for_review(engine) -> None:
    tank = seller_list(["BACHOK ANTIFRIZ 96518606", "NEXIA", "BOSKOS", "DONA"])
    with Session(engine) as session:
        load_catalogue(session, engine.catalogue)
        seller = supplier_by_name(session, "BOS-KOS")
        result = import_price_list(session, seller, tank, "list.xlsx", RECEIVED)
        assert (result.oem_confirmed, result.oem_held) == (0, 1)
        part = session.scalar(select(Product).where(Product.article_number == "96518606"))
        assert part.category_id == "CAT-COOL-TANK"
        assert (part.status, part.is_searchable) == ("DRAFT", False)
        assert not any(ref.verified for ref in part.reference_numbers)
        review = session.get(CatalogReviewItem, f"OEM-{part.id}-96518606")
        assert "Wheel Brake Cylinder" in review.review_reason and "DRAFT" in review.review_reason
        assert part.id not in [item.id for item in search_products(session, "96518606").items]

        # The same list again: still held, and no second note.
        again = import_price_list(session, seller, tank, "list-2.xlsx", RECEIVED)
        assert (again.oem_held, again.oem_flagged) == (0, 1)
        assert part.status == "DRAFT"
        count = select(func.count()).select_from(CatalogReviewItem)
        assert session.scalar(count) == 1

        # Staff checked it and put it on the site: a new list does not hide it again.
        part.status = "ACTIVE"
        import_price_list(session, seller, tank, "list-3.xlsx", RECEIVED)
        assert part.status == "ACTIVE"


def test_codes_not_in_the_file_or_only_on_kits_change_nothing(engine) -> None:
    rows = seller_list(
        ["VIJIMNOY PODSHIPNIK 96518531", "MATIZ", "BOSKOS", "DONA"],  # only a clutch kit lists it
        ["AMORTIZATOR OLDI 96999999", "NEXIA", "BOSKOS", "DONA"],  # not in the file
    )
    with Session(engine) as session:
        load_catalogue(session, engine.catalogue)
        result = import_price_list(session, supplier_by_name(session, "BOS-KOS"), rows, "list.xlsx",
                                   RECEIVED)
        assert (result.oem_confirmed, result.oem_held, result.oem_flagged) == (0, 0, 0)
        parts = session.scalars(select(Product)).all()
        assert {part.status for part in parts} == {"ACTIVE"}
        assert not session.scalar(select(func.count()).select_from(CatalogReviewItem))
        assert not session.scalar(select(func.count()).where(ReferenceNumber.verified.is_(True)))


def test_a_code_no_part_has_yet_is_described_from_the_file(engine) -> None:
    with Session(engine) as session:
        ensure_standard_part_types(session)
        load_catalogue(session, engine.catalogue)
        found = search_products(session, "96 273 708")
        assert found.total == 0
        part = found.catalogue_part
        # The discs-and-pads set is not the part itself; the two pad sets agree on the Matiz.
        assert (part.code, part.category.id) == ("96273708", "CAT-BRK-PAD")
        assert (part.part_types, part.cars) == (["Brake pad set"], ["Daewoo Matiz 0.8"])
        # Only kits list it: the file's own name, no part type of ours.
        kit = search_products(session, "96518531").catalogue_part
        assert (kit.category, kit.part_types) == (None, ["Clutch kit"])
        assert search_products(session, "96999999").catalogue_part is None  # not in the file
        assert search_products(session, "kalodka").catalogue_part is None  # not a code

        # A seller lists it: it is found, and stays "ours" with another car chosen.
        import_price_list(session, supplier_by_name(session, "BOS-KOS"),
                          seller_list(["KALODKA OLDI 96273708", "MATIZ", "BOSKOS", "KOMP"]),
                          "list.xlsx", RECEIVED)
        session.commit()
        found = search_products(session, "96273708")
        assert found.total == 1 and found.catalogue_part is None
        assert search_products(session, "96273708", vehicle_ids={"V-00002"}).catalogue_part is None


def test_parts_already_listed_are_checked_but_not_hidden(engine) -> None:
    rows = seller_list(
        ["KALODKA OLDI 96273708", "MATIZ", "BOSKOS", "KOMP"],
        ["BACHOK ANTIFRIZ 96518606", "NEXIA", "BOSKOS", "DONA"],
    )
    with Session(engine) as session:
        # The list came before the file: nothing to check against yet.
        import_price_list(session, supplier_by_name(session, "BOS-KOS"), rows, "list.xlsx", RECEIVED)
        load_catalogue(session, engine.catalogue)
        summary = check_catalogue(session)
        assert (summary["confirmed"], summary["wrong"], summary["review_notes"]) == (1, 1, 1)
        pads = session.scalar(select(Product).where(Product.article_number == "96273708"))
        assert any(ref.verified for ref in pads.reference_numbers)
        tank = session.scalar(select(Product).where(Product.article_number == "96518606"))
        assert (tank.status, tank.is_searchable) == ("ACTIVE", True)
        # Running it again adds nothing new.
        assert check_catalogue(session)["review_notes"] == 0
