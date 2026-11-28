"""The OEM corrections file: checked codes for sellers' rows (app/oem_corrections.py)."""

from io import BytesIO

import pytest
from openpyxl import Workbook
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import (
    Base,
    CatalogReviewItem,
    OemSuggestion,
    Product,
    RawSupplierProduct,
    ReferenceNumber,
    Supplier,
)
from app.normalization import normalize_code, normalize_text
from app.oem_corrections import apply_corrections, codes
from app.oem_reference import load_catalogue
from app.part_types import ensure_standard_part_types

HEADER = ["Source file", "Row in source", "Part name (as in file)", "Brand",
          "Brand OEM code (as in file)", "Correct OEM code",
          "What the brand code is on autodoc.parts", "Model", "autodoc.parts check",
          "Where the correct code comes from", "What was wrong / note"]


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


def row(source, number, name, seller, correct, autodoc, status, note=None):
    return [source, number, name, "BOSKOS", seller, correct, autodoc, "NEXIA", status, None, note]


@pytest.fixture
def session(tmp_path):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        ensure_standard_part_types(session)
        # The parts catalogue file: autodoc lists 94788122 on a ball joint.
        catalogue = tmp_path / "catalogue.xlsx"
        catalogue.write_bytes(workbook({"Parts": [
            ["Part ID", "Part type", "Brand", "Article no.", "Chevrolet / GM / Daewoo / Ravon OE codes"],
            ["1", "Ball Joint", "CTR", "CBKD-1", "94788122"],
        ]}))
        load_catalogue(session, catalogue)
        session.tmp = tmp_path
        yield session


def seller(session: Session, name: str) -> Supplier:
    supplier = Supplier(name=name, normalized_name=normalize_text(name))
    session.add(supplier)
    session.flush()
    return supplier


def part(session: Session, supplier: Supplier, source_row: int, name: str, category: str,
         *numbers: str, product_id: str | None = None) -> Product:
    product = session.get(Product, product_id) if product_id else None
    if product is None:
        product = Product(id=product_id or f"P-{supplier.id}-{source_row}", name=name,
                          normalized_name=normalize_text(name), category_id=category)
        session.add(product)
        for number in numbers:
            product.reference_numbers.append(ReferenceNumber(
                number=number, normalized_number=normalize_code(number), type="OE",
                source_supplier_id=supplier.id, cross_source="SUPPLIER", confidence="MEDIUM"))
    session.add(RawSupplierProduct(source_raw_id=f"RAW-{supplier.id}-{source_row}",
                                   supplier_id=supplier.id, source_row=source_row,
                                   product_id=product.id, raw_name=name, source_payload={}))
    session.flush()
    return product


def apply(session: Session, rows: list[list]):
    path = session.tmp / "Ehtiyot_qismlar_OEM.xlsx"
    path.write_bytes(workbook({"All parts": [HEADER, *rows]}))
    report = apply_corrections(session, path)
    session.commit()
    return report


def numbers(product: Product) -> dict[str, tuple[str, bool]]:
    return {ref.number: (ref.type, ref.verified) for ref in product.reference_numbers}


def notes(session: Session) -> dict[str, str]:
    return {item.raw_id: item.review_reason for item in session.scalars(select(CatalogReviewItem))}


def test_codes_are_read_as_the_file_writes_them() -> None:
    assert codes("96935785 / 96935787") == ["96935785", "96935787"]
    assert codes("P96813425") == ["96813425"]  # the sellers' GM prefix
    assert codes("SPARK 1.25/12620501 (no inlet code)") == ["12620501"]
    assert codes("Not verified") == codes("Correct code not found") == []


def test_checked_codes_are_added_and_marked_only_when_the_part_type_agrees(session) -> None:
    korea, boskos = seller(session, "KOREA"), seller(session, "BOS-KOS")
    pads = part(session, korea, 10, "KALODKA OLDI 96273708", "CAT-BRK-PAD", "96273708")
    tank = part(session, korea, 11, "RABOCHI BACHOG 58320-4F000", "CAT-COOL-TANK", "58320-4F000")
    gears = part(session, korea, 12, "BLOK SHESTERNA P94582220", "CAT-DRV-OTHER")
    trim = part(session, korea, 13, "SIDENA TAROQ LH 85710A80D00-L", "CAT-BODY-OTHER", "85710A80D00")
    joint = part(session, boskos, 20, "SHARAVOY (CBKD-1)", "CAT-SUS-BALL")
    other = part(session, boskos, 21, "SHARAVOY (CBKD-9)", "CAT-SUS-BALL")
    report = apply(session, [
        row("KOREA", 10, "KALODKA OLDI 96273708", "96273708", "96273708", "Brake pad set", "Matches"),
        row("KOREA", 11, "RABOCHI BACHOG 58320-4F000", "58320-4F000", "58320-4F000",
            "Wheel Brake Cylinder", "Matches"),
        row("KOREA", 12, "BLOK SHESTERNA P94582220", "P94582220", "Not verified",
            "Code not listed on autodoc.parts", "Not on autodoc"),
        row("KOREA", 13, "SIDENA TAROQ LH 85710A80D00-L", "85710A80D00-L", "Not verified",
            "Code not listed on autodoc.parts", "Not on autodoc"),
        # "BOS-KOS SECO UZ" is the seller BOS-KOS; the code comes from the seller's article.
        row("BOS-KOS SECO UZ", 20, "SHARAVOY (CBKD-1)", None, "94788122",
            "Ball Joint (found via article CBKD-1)", "Found by article number"),
        row("BOS-KOS SECO UZ", 21, "SHARAVOY (CBKD-9)", None, "96391550",
            "Ball Joint (found via article CBKD-9)", "Found by article number"),
    ])
    assert report.rows_matched == 6
    assert numbers(pads) == {"96273708": ("OE", True)}
    # Autodoc says brake cylinder, the part is a tank: not marked, a note for staff.
    assert numbers(tank) == {"58320-4F000": ("OE", False)}
    assert "Wheel Brake Cylinder" in notes(session)[f"OEMFILE-{tank.id}-583204f000"]
    assert numbers(gears) == {"94582220": ("OE", False)}
    assert numbers(trim) == {"85710A80D00": ("OE", False)}  # the side mark adds nothing
    # Our catalogue confirms the article's code; the other one only the file gives.
    assert numbers(joint) == {"94788122": ("OE", True)}
    assert numbers(other) == {"96391550": ("OE", False)}


def test_wrong_seller_codes_are_removed_and_typos_kept_as_the_sellers_code(session) -> None:
    korea = seller(session, "KOREA")
    lifter = part(session, korea, 30, "GIDROTALKATER 5233315", "CAT-ENG-VALVE", "5233315")
    gasket = part(session, korea, 31, "PROKLADKA GALOVKA TEMIR 96285525", "CAT-ENG-HGSK", "96285525")
    cylinder = part(session, korea, 32, "GLAVNY TORMOZNOY SILINDR 41700-43150", "CAT-BRK-OTHER",
                    "41700-43150")
    splitter = part(session, korea, 33, "BLOK TRAYNIK 9481890", "CAT-COOL-OTHER", "9481890")
    # The same wheel bearing code on a wheel bearing kit is right and stays.
    bearing = part(session, korea, 34, "PODSHIPNIK STUPICA 96285525", "CAT-SUS-HUB", "96285525")
    report = apply(session, [
        row("KOREA", 30, "GIDROTALKATER 5233315", "5233315", "05233315",
            "Tappet (found without the 0 too)", "Fixed"),
        row("KOREA", 31, "PROKLADKA GALOVKA TEMIR 96285525", "96285525", "96990185",
            "Wheel bearing kit, front axle", "Fixed"),
        row("KOREA", 32, "GLAVNY TORMOZNOY SILINDR 41700-43150", "41700-43150",
            "Correct code not found", "Clutch concentric slave cylinder", "Wrong – not fixed",
            "Code is a CLUTCH slave cylinder on autodoc"),
        row("KOREA", 33, "BLOK TRAYNIK 9481890", "9481890", "Correct code not found",
            "No exact match on autodoc", "Wrong – not fixed", "7 digits – a digit is missing."),
    ])
    # A lost leading 0: the right code is the OEM, the seller's spelling still finds the part.
    assert numbers(lifter) == {"5233315": ("SUPPLIER_SKU", False), "05233315": ("OE", True)}
    assert numbers(gasket) == {"96990185": ("OE", False)}
    assert numbers(cylinder) == {}
    assert numbers(splitter) == {"9481890": ("SUPPLIER_SKU", False)}
    assert numbers(bearing) == {"96285525": ("OE", False)}
    assert sorted(report.seller_codes_removed) == [f"{gasket.id} 96285525", f"{cylinder.id} 41700-43150"]
    reasons = notes(session)
    assert "olib tashlandi" in reasons[f"OEMFILE-{gasket.id}-96285525"]
    assert "96990185" in reasons[f"OEMFILE-{gasket.id}-96285525"]


def test_guesses_go_to_staff_and_merged_parts_get_no_codes(session) -> None:
    korea = seller(session, "KOREA")
    shock = part(session, korea, 40, "AMORTIZATOR OLDI", "CAT-SUS-SHOCK")
    valves = part(session, korea, 41, "KLAPIN 96935785/12620501", "CAT-ENG-VALVE",
                  "96935785", "12620501", product_id="P-VALVES")
    part(session, korea, 42, "KLAPIN 96463002/12620501", "CAT-ENG-VALVE", product_id="P-VALVES")
    pump = part(session, korea, 43, "PROKLADKA ISPARITEL 96143564", "CAT-ENG-GSK", "96143564")
    rows = [
        row("KOREA", 40, "AMORTIZATOR OLDI", None, "96424025", "Shock absorber – matched by model",
            "Found by model (low confidence)", "Other codes for this part: 96424401"),
        row("KOREA", 41, "KLAPIN 96935785/12620501", "96935785 / 12620501", "96935785 / 96935787",
            "12620501: No exact match on autodoc", "Fixed"),
        row("KOREA", 42, "KLAPIN 96463002/12620501", "96463002 / 12620501", "96463002 / 96463003",
            "12620501: No exact match on autodoc", "Fixed"),
        row("KOREA", 43, "PROKLADKA ISPARITEL 96143564", "96143564", "96143564",
            "Injection pump (only 1 listing, LUCAS)", "Check", "Cannot confirm."),
    ]
    report = apply(session, rows)
    assert numbers(shock) == {}
    suggestion = session.scalar(select(OemSuggestion))
    assert (suggestion.product_id, suggestion.number, suggestion.status) == (shock.id, "96424025", "NEW")
    assert "96424401" in suggestion.note
    # Two cars' valve sets became one part: the wrong code goes, nothing is added.
    assert report.merged_parts == ["P-VALVES"]
    assert numbers(valves) == {"96935785": ("OE", False)}
    assert "96463003" in notes(session)["OEMFILE-P-VALVES-merged"]
    assert numbers(pump) == {"96143564": ("OE", False)}
    assert "Cannot confirm" in notes(session)[f"OEMFILE-{pump.id}-96143564"]

    # The same file again changes nothing.
    again = apply(session, rows)
    assert (again.codes_added, again.codes_checked, again.suggestions, again.notes) == (0, 0, 0, 0)
    assert again.seller_codes_removed == again.seller_codes_kept == []


def test_a_file_that_does_not_match_the_sellers_lists_changes_nothing(session) -> None:
    korea = seller(session, "KOREA")
    pads = part(session, korea, 10, "KALODKA OLDI 96273708", "CAT-BRK-PAD", "96273708")
    session.commit()
    with pytest.raises(ValueError, match="do not match"):
        apply(session, [
            row("KOREA", 10, "AMORTIZATOR ORQA", "96273708", "96273708", "Brake pad set", "Matches"),
        ])
    session.rollback()
    assert numbers(pads) == {"96273708": ("OE", False)}
    with pytest.raises(ValueError, match="No seller"):
        apply(session, [row("OTHER SHOP", 10, "KALODKA OLDI 96273708", "1", "1", "", "Matches")])
