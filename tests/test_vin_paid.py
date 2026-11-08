"""VIN layer 3: the exact build from the paid provider (17vin), paid for once per car."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from starlette.testclient import TestClient

from app import vin_cars, vin_paid
from app.database import get_session
from app.main import app
from app.models import Base, VinBuild, VinPaidCall
from app.vin import check, load_wmi
from tests.conftest import admin_login

MERCEDES, MERCEDES_2 = "WDD2130421A000001", "WDD2130421A000777"
UZAUTO = "XWB3D31UDBA000001"

# A 3001 answer shaped like 17vin's documentation, for a Mercedes.
FOUND = {"code": 1, "msg": "success", "data": {
    "model_year_from_vin": "", "epc": "benz", "epc_id": "W213", "matching_mode": "exact_match",
    "brand": "奔驰", "build_date": "201806",
    "model_list": [{
        "Brand_en": "Mercedes-Benz", "Model_en": "E-Class", "Model_year": "2018", "Sales_version_en": "E 200",
        "Model_detial_en": "Mercedes-Benz E-Class E 200 2.0T 2018", "Cc": "2.0T", "Engine_no": "M274",
        "Fuel_type": "汽油", "Transmission_detail_en": "9-speed automatic", "Driving_mode": "前置后驱",
        "Body_type": "三厢车", "Trans_code": "725.0", "Chassis_code": "W213",
    }],
    "model_original_epc_list": [{"Epc_id": 1, "CarAttributes": [
        {"Language": "en", "IsMajorAttribute": True, "Col_name": "Model code", "Col_value": "213.042"},
        {"Language": "en", "IsMajorAttribute": False, "Col_name": "Paint", "Col_value": "149 Polar white"},
        {"Language": "zh", "IsMajorAttribute": True, "Col_name": "车型", "Col_value": "E200"},
    ]}],
}}
NO_DATA = {"code": 0, "msg": "no data", "data": []}


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        load_wmi(session)
    return engine


@pytest.fixture
def provider(monkeypatch):
    """17vin switched on, answering from `provider.answers` (VIN → answer) and counting calls."""
    monkeypatch.setattr(vin_cars, "fetch_vpic", lambda number: {"Make": "MERCEDES-BENZ", "ErrorCode": "1"})
    for name, value in (("vin17_user", "megaparts"), ("vin17_password", "secret"),
                        ("vin17_daily_limit", 100), ("vin17_visitor_daily_limit", 3)):
        monkeypatch.setattr(vin_paid.settings, name, value)

    provider = SimpleNamespace(answers={}, calls=[])

    def fake(path):
        provider.calls.append(path)
        return provider.answers.get(path.removeprefix("/?vin="), FOUND)

    monkeypatch.setattr(vin_paid, "fetch_17vin", fake)
    return provider


@pytest.fixture
def client(engine, provider):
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


def car(client, number: str) -> dict:
    response = client.post("/api/v1/vin/car", json={"vin": number})
    assert response.status_code == 200, response.text
    return response.json()


def build(client, number: str, session_id: str = "buyer-a"):
    return client.post("/api/v1/vin/build", json={"vin": number, "session_id": session_id})


def test_requests_are_signed_as_17vin_documents(monkeypatch) -> None:
    # The worked example in 17vin's API 1003.
    for name, value in (("vin17_user", "myusername"), ("vin17_password", "mypassword"),
                        ("vin17_url", "http://api.17vin.com:8080")):
        monkeypatch.setattr(vin_paid.settings, name, value)
    assert vin_paid.signed_url("/?vin=LFMGJE720DS070251") == (
        "http://api.17vin.com:8080/?vin=LFMGJE720DS070251&user=myusername&token=92882f5ad20cf8f3330e970af12b4214"
    )


def test_reads_17vins_documented_answer() -> None:
    # The Camry in 17vin's API 3001 example.
    data = {"model_year_from_vin": "2015", "epc": "toyota", "epc_id": "1152", "matching_mode": "exact_match",
            "build_date": "201506", "model_list": [{
                "Brand_en": "Toyota", "Model_en": "Camry", "Model_year": "2015", "Cc": "2.0L", "Engine_no": "6AR",
                "Fuel_type": "汽油", "Driving_mode": "前置前驱", "Body_type": "三厢车",
                "Model_detail": "丰田 凯美瑞 2.0l 手自一体(6档) 精英版 2015年款"}],
            "model_original_epc_list": [{"Epc_id": 1152, "CarAttributes": [
                {"Language": "en", "IsMajorAttribute": True, "Col_name": "Model code", "Col_value": "ASV51L-JETEHC"}]}]}
    found = vin_paid.build_from(data, check("JTNBE46K073012345"))
    assert (found["make"], found["model"], found["model_year"], found["engine_code"], float(found["engine_l"])) == \
        ("Toyota", "Camry", 2015, "6AR", 2.0)
    assert (found["fuel"], found["drive"], found["body"], found["model_code"], found["build_date"], found["exact"]) == \
        ("PETROL", "FWD", "SEDAN", "ASV51L-JETEHC", "201506", True)


def test_nothing_is_offered_or_spent_until_configured(client, provider, monkeypatch) -> None:
    monkeypatch.setattr(vin_paid.settings, "vin17_password", "")
    assert car(client, MERCEDES)["build_available"] is False
    assert build(client, MERCEDES).status_code == 409
    assert provider.calls == []


def test_the_exact_build_is_paid_for_once_and_teaches_layer_2(client, provider, engine) -> None:
    assert car(client, MERCEDES)["build_available"] is True
    response = build(client, MERCEDES)
    assert response.status_code == 200, response.text
    found = response.json()
    assert (found["source"], found["make"], found["model"], found["model_year"], found["transmission"]) == \
        ("PAID", "Mercedes-Benz", "E-Class", 2018, "AUTOMATIC")
    assert (found["build"]["status"], found["build"]["engine_code"], found["build"]["engine_l"], found["build"]["model_code"],
            found["build_available"]) == ("FOUND", "M274", "2.0", "213.042", False)
    # The maker's options in English only.
    assert [option["name"] for option in found["build"]["options"]] == ["Model code", "Paint"]
    assert build(client, MERCEDES).status_code == 200 and car(client, MERCEDES)["build"]["status"] == "FOUND"
    assert provider.calls == [f"/?vin={MERCEDES}"]
    # The next car with the same pattern is known free, from the paid answer.
    neighbour = car(client, MERCEDES_2)
    assert (neighbour["source"], neighbour["model"], neighbour["build_available"]) == ("PATTERN", "E-Class", True)
    with Session(engine) as session:
        assert session.scalar(select(VinPaidCall.status)) == "FOUND"


def test_local_cars_never_cost_money(client, provider) -> None:
    assert car(client, UZAUTO)["build_available"] is False
    assert build(client, UZAUTO).status_code == 409
    assert provider.calls == []


def test_a_vin_the_provider_doesnt_know_is_asked_again_after_a_month(client, provider, engine) -> None:
    provider.answers[MERCEDES] = NO_DATA
    first = build(client, MERCEDES).json()
    assert (first["found"], first["build"], first["build_available"]) == (False, {"status": "NO_DATA"}, False)
    build(client, MERCEDES)
    assert len(provider.calls) == 1
    with Session(engine) as session:
        session.get(VinBuild, MERCEDES).updated_at = datetime.now(UTC) - timedelta(days=31)
        session.commit()
    assert car(client, MERCEDES)["build_available"] is True
    provider.answers.pop(MERCEDES)
    assert build(client, MERCEDES).json()["build"]["status"] == "FOUND"
    assert len(provider.calls) == 2


def test_daily_limits_cap_the_spending(client, provider, monkeypatch) -> None:
    monkeypatch.setattr(vin_paid.settings, "vin17_visitor_daily_limit", 1)
    monkeypatch.setattr(vin_paid.settings, "vin17_daily_limit", 2)
    assert build(client, MERCEDES, "buyer-a").status_code == 200
    refused = build(client, MERCEDES_2, "buyer-a")
    assert (refused.status_code, refused.json()["detail"]) == (429, "LIMIT")
    assert build(client, MERCEDES_2, "buyer-b").status_code == 200
    assert build(client, "WDD2130421A000999", "buyer-c").status_code == 429
    assert len(provider.calls) == 2


def test_provider_failures_are_shown_to_staff_and_not_kept(client, provider, engine) -> None:
    provider.answers[MERCEDES] = {"code": 1005, "msg": "quota exhausted"}
    refused = build(client, MERCEDES)
    assert (refused.status_code, refused.json()["detail"]) == (502, "PROVIDER")
    provider.answers[MERCEDES] = None
    assert build(client, MERCEDES).status_code == 502
    with Session(engine) as session:
        assert session.get(VinBuild, MERCEDES) is None
        assert session.scalars(select(VinPaidCall.status).order_by(VinPaidCall.id)).all() == ["ACCOUNT", "OFFLINE"]
    admin_login(client)
    stats = client.get("/api/admin/vin/paid").json()
    assert (stats["configured"], stats["today"], stats["problem"]["status"]) == (True, 2, "OFFLINE")
    assert (stats["months"][0]["calls"], stats["months"][0]["failed"], stats["months"][0]["cost"]) == (2, 2, 0)


def test_staff_see_what_was_spent(client, provider) -> None:
    build(client, MERCEDES)
    provider.answers[MERCEDES_2] = NO_DATA
    build(client, MERCEDES_2, "buyer-b")
    assert client.get("/api/admin/vin/paid").status_code == 401
    admin_login(client)
    stats = client.get("/api/admin/vin/paid").json()
    month = stats["months"][0]
    assert (month["calls"], month["found"], month["not_found"], month["cost"]) == (2, 1, 1, 0.18)
    assert (stats["today"], stats["builds"], stats["problem"]) == (2, 1, None)
    # 17vin's balance answer (API 1002) is in Chinese.
    provider.answers["/?action=myapicount"] = {"code": 1, "data": [{"Username": "megaparts", "Count": "余额:280.63元", "Remark": "MegaParts"}]}
    assert client.post("/api/admin/vin/paid/balance").json() == {"balance": "280.63 yuan", "remark": "MegaParts"}
