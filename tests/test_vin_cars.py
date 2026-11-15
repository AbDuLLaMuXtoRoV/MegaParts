"""VIN layer 2: model and engine from the cache, vPIC and patterns customers teach us."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app import vin_cars
from app.database import get_session
from app.main import app
from app.models import Base, Fitment, Product, VdsPattern, Vehicle, VinLookup
from app.normalization import normalize_text
from app.vin import check_digit, load_wmi
from app.vin_cars import vpic_car
from tests.conftest import admin_login


def vin(body: str) -> str:
    """A VIN with its check digit filled in (position 9 of `body` is a placeholder)."""
    return body[:8] + check_digit(body) + body[9:]


HONDA = "1HGCM82633A004352"
MALIBU = vin("1G11C5SL0EF123456")
MERCEDES, MERCEDES_2, MERCEDES_3 = "WDD2130421A000001", "WDD2130421A000777", "WDD2130421A000999"
UZAUTO, UZAUTO_2 = "XWB3D31UDBA000001", "XWB3D31UDBA000555"

VPIC = {
    HONDA: {"Make": "HONDA", "Model": "Accord", "ModelYear": "2003", "Trim": "EX-V6", "BodyClass": "Coupe",
            "DisplacementL": "2.998832712", "EngineCylinders": "6", "FuelTypePrimary": "Gasoline",
            "TransmissionStyle": "Automatic", "PlantCountry": "UNITED STATES (USA)", "ErrorCode": "0"},
    MALIBU: {"Make": "CHEVROLET", "Model": "Malibu", "ModelYear": "2014", "Trim": "LT",
             "BodyClass": "Sedan/Saloon", "DisplacementL": "2.5", "EngineCylinders": "4",
             "FuelTypePrimary": "Gasoline", "DriveType": "FWD/Front-Wheel Drive", "ErrorCode": "0"},
}


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        load_wmi(session)
        for vehicle_id, make, model, generation, years in (
            ("V-00024", "Chevrolet", "Malibu", "VIII (V300) · 2.4", (2012, 2016)),
            ("V-00004", "Daewoo", "Nexia", "N150 · 1.6 DOHC 16V", (2008, 2016)),
            ("V-00002", "Daewoo", "Nexia", "N100 · 1.5 SOHC 8V", (1996, 2008)),
        ):
            session.add(Vehicle(id=vehicle_id, make=make, model=model, generation=generation, vin_wmi="XWB",
                                year_from=years[0], year_to=years[1],
                                normalized_text=normalize_text(f"{make} {model} {generation}")))
        session.commit()
    return engine


@pytest.fixture
def vpic_calls(monkeypatch):
    calls = []

    def fake(number):
        calls.append(number)
        if number in VPIC:
            return {key: None for key in vin_cars.VPIC_FIELDS} | VPIC[number]
        # vPIC knows the make of other VINs, nothing more.
        return {key: None for key in vin_cars.VPIC_FIELDS} | {"Make": "MERCEDES-BENZ", "ErrorCode": "1,8"}

    monkeypatch.setattr(vin_cars, "fetch_vpic", fake)
    return calls


@pytest.fixture
def client(engine, vpic_calls):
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


def car(client, number: str, **extra) -> dict:
    response = client.post("/api/v1/vin/car", json={"vin": number, **extra})
    assert response.status_code == 200, response.text
    return response.json()


def answer(client, number: str, session_id: str, **body) -> dict:
    response = client.post("/api/v1/vin/confirm", json={"vin": number, "session_id": session_id, **body})
    assert response.status_code == 200, response.text
    return response.json()


def test_vpic_words_become_codes() -> None:
    base = {"ErrorCode": "0", "Make": "TOYOTA", "Model": "RAV4"}
    hybrid = vpic_car(base | {"FuelTypePrimary": "Gasoline", "ElectrificationLevel": "HEV (Hybrid Electric Vehicle) - Level Unknown",
                              "BodyClass": "Sport Utility Vehicle (SUV)/Multi-Purpose Vehicle (MPV)",
                              "DriveType": "AWD/All-Wheel Drive", "TransmissionStyle": "Continuously Variable Transmission (CVT)"})
    assert (hybrid["make"], hybrid["fuel"], hybrid["body"], hybrid["drive"], hybrid["transmission"]) == ("Toyota", "HYBRID", "SUV", "AWD", "CVT")
    electric = vpic_car(base | {"ElectrificationLevel": "BEV (Battery Electric Vehicle)", "FuelTypePrimary": "Electric"})
    assert electric["fuel"] == "ELECTRIC"
    assert vpic_car(base | {"ErrorCode": "1"}) is None and vpic_car({"ErrorCode": "0", "Make": "BMW"}) is None


def test_vpic_answers_us_cars_once_and_the_cache_after(client, vpic_calls) -> None:
    first = car(client, HONDA)
    assert (first["found"], first["source"], first["decoded_by"], first["confidence"]) == (True, "VPIC", "VPIC", "CONFIRMED")
    assert (first["make"], first["model"], first["model_year"], first["trim"]) == ("Honda", "Accord", 2003, "EX-V6")
    assert (first["engine_l"], first["cylinders"], first["fuel"], first["body"], first["transmission"]) == ("3.0", 6, "PETROL", "COUPE", "AUTOMATIC")
    assert first["plant_country"] == "US" and first["site_car"] is None
    again = car(client, HONDA)
    assert (again["decoded_by"], again["model"]) == ("CACHE", "Accord")
    assert vpic_calls == [HONDA]


def test_a_us_car_the_site_sells_parts_for_gets_its_generation(client) -> None:
    malibu = car(client, MALIBU)
    assert malibu["site_car"] == {"make": "Chevrolet", "model": "Malibu", "vehicle_id": "V-00024"}
    assert (malibu["body"], malibu["drive"]) == ("SEDAN", "FWD")


def test_european_cars_are_learned_from_customers(client, engine, vpic_calls) -> None:
    unknown = car(client, MERCEDES)
    assert (unknown["found"], unknown["decoded_by"], unknown["choices"]) == (False, "NONE", [])
    assert car(client, MERCEDES)["found"] is False
    assert vpic_calls == [MERCEDES]  # vPIC's "make only" answer is kept too

    told = answer(client, MERCEDES, "buyer-a", correct=False, make="Mercedes-Benz", model="E-Class", model_year=2018)
    assert (told["source"], told["make"], told["model"]) == ("CUSTOMER", "Mercedes-Benz", "E-Class")
    assert car(client, MERCEDES)["decoded_by"] == "CACHE"
    # Another car with the same pattern is now decoded free, as a probable answer.
    probable = car(client, MERCEDES_2)
    assert (probable["source"], probable["decoded_by"], probable["confidence"], probable["model"]) == ("PATTERN", "PATTERN", "LIKELY", "E-Class")
    # A second customer's "yes" confirms it; answering again does not count twice.
    answer(client, MERCEDES_2, "buyer-b", correct=True)
    answer(client, MERCEDES_2, "buyer-b", correct=True)
    confirmed = car(client, MERCEDES_3)
    assert (confirmed["confidence"], confirmed["model"], confirmed["model_year"]) == ("CONFIRMED", "E-Class", 2018)
    with Session(engine) as session:
        assert session.scalar(select(VdsPattern.votes)) == 2


def test_a_wrong_guess_loses_its_vote(client) -> None:
    answer(client, MERCEDES, "buyer-a", correct=False, make="Mercedes-Benz", model="E-Class")
    assert car(client, MERCEDES_2)["model"] == "E-Class"
    corrected = answer(client, MERCEDES_2, "buyer-c", correct=False, make="Mercedes-Benz", model="C-Class")
    assert corrected["model"] == "C-Class"
    assert car(client, MERCEDES_3)["model"] == "C-Class"


def test_local_cars_are_chosen_from_the_sites_list(client, engine) -> None:
    with Session(engine) as session:
        product = Product(id="P-1", name="Nexia filter", normalized_name="nexia filter", search_text="nexia filter")
        product.fitments.append(Fitment(vehicle_id="V-00004"))
        session.add(product)
        session.commit()
    unknown = car(client, UZAUTO)
    assert unknown["found"] is False
    # Cars with more parts first: Nexia (1 part) before Malibu (none), though M sorts before N.
    assert unknown["choices"] == [{"make": "Daewoo", "model": "Nexia"}, {"make": "Chevrolet", "model": "Malibu"}]
    chosen = answer(client, UZAUTO, "buyer-a", correct=False, vehicle_id="V-00004")
    assert (chosen["model"], chosen["site_car"]) == ("Nexia", {"make": "Daewoo", "model": "Nexia", "vehicle_id": "V-00004"})
    neighbour = car(client, UZAUTO_2)
    assert (neighbour["source"], neighbour["model"], neighbour["site_car"]["vehicle_id"]) == ("PATTERN", "Nexia", "V-00004")


def test_the_vin_list_decodes_local_cars(client, engine) -> None:
    rows = vin_cars.read_pattern_seed()
    assert rows and all(len(row["key"]) == 9 and row["votes"] >= 1 and row["sources"] == "FILE" for row in rows)
    with Session(engine) as session:
        vehicles = set(session.scalars(select(Vehicle.id)))
        # As the migration loads it: generations the catalogue lacks are left to the model.
        session.add_all(VdsPattern(**row | {"vehicle_id": row["vehicle_id"] if row["vehicle_id"] in vehicles else None})
                        for row in rows)
        session.commit()
    # A 2020 Damas not in the list: three Damas of that pattern and year were.
    damas = car(client, "XWB7T12YDLP000123")
    assert (damas["source"], damas["confidence"], damas["make"], damas["model"], damas["model_year"]) == (
        "PATTERN", "CONFIRMED", "Daewoo", "Damas", 2020)
    nexia = car(client, "XWB3L32BDAA000001")
    assert (nexia["model"], str(nexia["engine_l"]), nexia["site_car"]["vehicle_id"]) == ("Nexia", "1.5", "V-00004")
    # A newer Cobalt than the list has: the same positions 1–8, so probably a Cobalt.
    cobalt = car(client, "XWBJF69VEPA000001")
    assert (cobalt["model"], cobalt["confidence"]) == ("Cobalt", "LIKELY")


def test_vpic_out_of_reach_is_asked_again_later(client, monkeypatch) -> None:
    monkeypatch.setattr(vin_cars, "fetch_vpic", lambda number: None)
    assert car(client, HONDA)["found"] is False
    monkeypatch.setattr(vin_cars, "fetch_vpic", lambda number: {key: None for key in vin_cars.VPIC_FIELDS} | VPIC[HONDA])
    assert car(client, HONDA)["decoded_by"] == "VPIC"


def test_each_vin_records_how_its_car_was_found(client, engine) -> None:
    lookup_id = client.post("/api/v1/vin/decode", json={"vin": HONDA, "session_id": "s-1"}).json()["lookup_id"]
    car(client, HONDA, lookup_id=lookup_id)
    other = client.post("/api/v1/vin/decode", json={"vin": MERCEDES, "session_id": "s-1"}).json()["lookup_id"]
    car(client, MERCEDES, lookup_id=other)
    with Session(engine) as session:
        rows = session.execute(select(VinLookup.vin, VinLookup.decoded_by, VinLookup.model).order_by(VinLookup.id)).all()
    assert rows == [(HONDA, "VPIC", "Accord"), (MERCEDES, "NONE", None)]
    assert client.get("/api/admin/vin/stats").status_code == 401
    admin_login(client)
    month = client.get("/api/admin/vin/stats").json()["months"][0]
    assert month["month"] == datetime.now(UTC).strftime("%Y-%m")
    assert (month["entered"], month["identified"], month["vpic"], month["none"], month["free_share"]) == (2, 2, 1, 1, 50)


def test_answers_need_a_valid_vin_and_a_car(client) -> None:
    assert client.post("/api/v1/vin/car", json={"vin": "1HGCM82633A004353"}).status_code == 422
    assert client.post("/api/v1/vin/confirm", json={"vin": MERCEDES, "correct": False}).status_code == 422


def test_answer_key_measures_models_from_vpic(engine, vpic_calls, tmp_path) -> None:
    from app.vin import check_answer_key

    key = tmp_path / "answer-key.csv"
    key.write_text(
        "vin,make,model,market\n"
        f"{HONDA},Honda,Accord,US\n{MALIBU},Chevrolet,Cruze,\n{MERCEDES},Mercedes-Benz,E-Class,EU\n",
        encoding="utf-8",
    )
    with Session(engine) as session:
        report = check_answer_key(session, key)
    assert (report["us_market"], report["us_right_from_vpic"]) == (2, 1)
    assert report["model_wrong"] == [(MALIBU, "Cruze", "Malibu", "VPIC")]
    assert report["model_unknown"] == [(MERCEDES, "E-Class")]
