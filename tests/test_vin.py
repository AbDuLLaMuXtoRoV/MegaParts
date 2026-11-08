"""VIN rules (layer 1 of the VIN decoder plan): clean, validate, read maker, country and year."""

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app.database import get_session
from app.main import app
from app.models import Base, ManufacturerCode, VinLookup
from app.schemas import ReservationCreate
from app.vin import check, check_answer_key, clean, country_of, load_wmi, model_year

# Published examples of the check digit calculation.
VALID_US = ("1M8GDM9AXKP042788", "1HGCM82633A004352", "11111111111111111", "5GZCZ43D13S812715")
UZAUTO = "XWB3K32CDJA123456"


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        load_wmi(session)
        session.merge(ManufacturerCode(code="1HG", make="Honda", manufacturer="American Honda Motor Co., Inc.", country="US"))
        session.merge(ManufacturerCode(code="WDD", make="Mercedes-Benz", manufacturer="Mercedes-Benz Cars", country="DE"))
        session.commit()
    return engine


@pytest.fixture
def client(engine):
    factory = sessionmaker(engine)

    def override_session():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def test_input_is_cleaned_and_the_format_checked() -> None:
    assert clean(" xwb-3k32 cdja123456 ") == (UZAUTO, False)
    # VINs never contain I, O or Q: O and I are read as 0 and 1.
    assert clean("XWB3K32CDJA1234O6") == ("XWB3K32CDJA123406", True)
    assert check("").problem == "EMPTY"
    assert (check("XWB3K32CD").problem, check("XWB3K32CD").length) == ("LENGTH", 9)
    assert check("XWB3K32CDJA12345Q").problem == "CHARACTERS"
    assert check("XWB3K32CDJA12345*").problem == "CHARACTERS"


def test_check_digit_blocks_typos_only_where_it_is_always_used() -> None:
    for vin in VALID_US:
        result = check(vin)
        assert (result.valid, result.check_digit, result.warnings) == (True, "OK", []), vin
    # A US car with one mistyped character: a typo, ask to re-check.
    typo = check("1HGCM82633A004353")
    assert (typo.valid, typo.problem, typo.check_digit_required) == (False, "CHECK_DIGIT", True)
    # Chinese-market cars always carry it too.
    assert check("LGXC16DF4K0000001").check_digit_required
    # Many European cars don't use it: only a warning, never a block.
    european = check("WDD2050461F123456")
    assert (european.valid, european.check_digit, european.warnings) == (True, "WRONG", ["CHECK_DIGIT"])


def test_model_year_is_the_latest_possible_and_trusted_for_some_markets() -> None:
    assert [model_year(code, 2026) for code in "AJTVY19"] == [2010, 2018, 2026, 2027, 2000, 2001, 2009]
    assert model_year("U", 2026) is None  # U, Z and 0 are not year codes
    us = check("1HGCM82633A004352", today=2026)
    assert (us.model_year, us.year_trusted) == (2003, True)
    european = check("WDD2050461F123456", today=2026)
    assert european.year_trusted is False


def test_country_comes_from_the_first_two_characters() -> None:
    expected = {
        "WBA": "DE", "WDD": "DE", "JTD": "JP", "KMH": "KR", "KNA": "KR", "LGX": "CN", "1HG": "US",
        "4T1": "US", "2T1": "CA", "3VW": "MX", "XTA": "RU", "SAL": "GB", "VF1": "FR", "ZFA": "IT",
        "9BW": "BR", "TMB": "CZ", "U5Y": "SK", "VSS": "ES", "YV1": "SE", "NMT": "TR",
    }
    assert {code: country_of(code) for code in expected} == expected


def test_decoding_reads_the_maker_and_saves_every_attempt(client, engine) -> None:
    uzauto = client.post("/api/v1/vin/decode", json={"vin": "xwb3k32cdja123456", "session_id": "s-1", "source": "car"}).json()
    assert uzauto["valid"] and uzauto["vin"] == UZAUTO
    assert (uzauto["manufacturer"], uzauto["country"], uzauto["year_trusted"]) == ("UzAuto Motors (GM Uzbekistan)", "UZ", False)
    honda = client.post("/api/v1/vin/decode", json={"vin": "1HG CM826 33A004352"}).json()
    assert (honda["make"], honda["country"], honda["model_year"], honda["year_trusted"]) == ("Honda", "US", 2003, True)
    unknown = client.post("/api/v1/vin/decode", json={"vin": "SBXLMAMH1AA123456"}).json()
    assert unknown["valid"] and "UNKNOWN_MAKER" in unknown["warnings"] and unknown["country"] == "GB"
    typo = client.post("/api/v1/vin/decode", json={"vin": "1HGCM82633A00435"}).json()
    assert (typo["valid"], typo["problem"], typo["length"]) == (False, "LENGTH", 16)
    # Showing a VIN saved earlier is not a new entry.
    client.post("/api/v1/vin/decode", json={"vin": UZAUTO, "save": False})
    with Session(engine) as session:
        saved = session.scalars(select(VinLookup).order_by(VinLookup.id)).all()
    assert [(row.raw_input, row.valid, row.problem) for row in saved] == [
        ("xwb3k32cdja123456", True, None),
        ("1HG CM826 33A004352", True, None),
        ("SBXLMAMH1AA123456", True, None),
        ("1HGCM82633A00435", False, "LENGTH"),
    ]
    assert (saved[0].vin, saved[0].session_id, saved[0].source, saved[0].country) == (UZAUTO, "s-1", "car", "UZ")
    assert saved[1].model_year == 2003 and saved[0].model_year is None


def test_reservations_clean_the_vin_and_refuse_typos() -> None:
    base = {"session_id": "s", "product_id": "P1", "supplier_offer_id": 1}
    assert ReservationCreate(**base, vin=" xwb-3k32cdja123456 ").vin == UZAUTO
    assert ReservationCreate(**base, vin="").vin is None
    with pytest.raises(ValidationError, match="check digit"):
        ReservationCreate(**base, vin="1HGCM82633A004353")
    with pytest.raises(ValidationError, match="17 characters"):
        ReservationCreate(**base, vin="XWB0O0")


def test_answer_key_measures_brand_country_and_rejections(engine, tmp_path) -> None:
    key = tmp_path / "answer-key.csv"
    key.write_text(
        "vin,make,country,year\n"
        f"{UZAUTO},Chevrolet,UZ,\n"
        "1HGCM82633A004352,Honda,US,2003\n"
        "WDD2050461F123456,BMW,DE,\n"
        "1HGCM82633A004353,Honda,US,2003\n",
        encoding="utf-8",
    )
    with Session(engine) as session:
        report = check_answer_key(session, key)
        assert session.scalar(select(func.count(VinLookup.id))) == 0  # measuring saves nothing
    assert report["vins"] == 4
    assert report["rejected"] == [("1HGCM82633A004353", "CHECK_DIGIT")]
    assert report["make_wrong"] == [("WDD2050461F123456", "BMW", "Mercedes-Benz")]
    assert report["country_wrong"] == [] and report["year_wrong"] == []
