"""The car behind a VIN: layer 2 of the VIN decoder plan (docs/vin-decoder.md).

Turns a valid VIN into "Honda Accord EX-V6, 2003, petrol, 3.0 L" from three sources, tried in
order, so customers see their car at once and at no cost:

A. vin_cache: a VIN answered before is answered again at once.
B. NHTSA vPIC, free, for cars built for the US market (the US auction imports). Accepted only
   when it decodes clean (ErrorCode 0) with a model; other VINs come back with the make only.
   Its answer is kept either way, so vPIC is asked once per VIN.
C. vds_patterns: VIN positions 1–8 plus 10 → model and engine. Customers fill it: "Is this
   your car?" — yes confirms a pattern, no plus the car they choose adds one. One source is
   LIKELY, two or more agreeing are CONFIRMED. Paid lookups (layer 3, app/vin_paid.py) vote too,
   and so do VIN lists staff are given (app/data/vds_seed.csv, loaded by a migration).

When nothing knows the model, the customer tells us, and the next car with the same pattern is
decoded from that.
"""

from __future__ import annotations

import csv
import json
import re
import urllib.request
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_session
from app.models import Fitment, VdsPattern, Vehicle, VinCar, VinFeedback, VinLookup
from app.vin import DATA_DIR, VPIC_API, VPIC_COUNTRIES, VinResult, decode, display_name

VPIC_TIMEOUT = 8
# What vPIC returns that we keep (the plan's list).
VPIC_FIELDS = (
    "Make", "Model", "ModelYear", "Trim", "Series", "BodyClass", "DisplacementL", "EngineCylinders",
    "FuelTypePrimary", "ElectrificationLevel", "DriveType", "TransmissionStyle", "PlantCountry",
    "ErrorCode", "ErrorText",
)

# vPIC's words → the codes the storefront translates.
_BODIES = (
    ("PICKUP", ("pickup",)), ("MINIVAN", ("minivan",)), ("VAN", ("van",)),
    ("CROSSOVER", ("crossover", "cuv")), ("SUV", ("sport utility", "suv")), ("WAGON", ("wagon",)),
    ("CONVERTIBLE", ("convertible", "cabriolet", "roadster")), ("COUPE", ("coupe",)),
    ("HATCHBACK", ("hatchback", "liftback")), ("SEDAN", ("sedan", "saloon")),
)
_DRIVES = (
    ("4WD", ("4wd", "4x4", "4-wheel")), ("AWD", ("awd", "all-wheel", "all wheel")),
    ("FWD", ("fwd", "front-wheel", "front wheel")), ("RWD", ("rwd", "rear-wheel", "rear wheel")),
)
_TRANSMISSIONS = (
    ("CVT", ("cvt", "continuously variable")), ("DCT", ("dct", "dual-clutch", "dual clutch")),
    ("AMT", ("automated manual", "amt")), ("MANUAL", ("manual", "standard")),
    ("AUTOMATIC", ("automatic",)),
)
_FUELS = (
    ("DIESEL", ("diesel",)), ("ELECTRIC", ("electric",)), ("GAS", ("natural gas", "cng", "lpg", "propane")),
    ("PETROL", ("gasoline", "petrol", "flexible fuel", "ethanol")),
)


def _code(text: str | None, table: tuple) -> str | None:
    words = (text or "").lower()
    return next((code for code, needles in table if any(needle in words for needle in needles)), None)


def _number(text: str | None) -> Decimal | None:
    try:
        return Decimal(str(text)).quantize(Decimal("0.1")) if text not in (None, "") else None
    except InvalidOperation:
        return None


def _integer(text: str | None) -> int | None:
    return int(text) if text and str(text).isdigit() else None


def pattern_key(vin: str) -> str:
    """Positions 1–8 (maker, model, body, engine) and 10 (the year for most makers)."""
    return vin[:8] + vin[9]


def fetch_vpic(vin: str) -> dict | None:
    """vPIC's answer for one VIN, or None when vPIC can't be reached (then nothing is kept)."""
    request = urllib.request.Request(
        f"{VPIC_API}/DecodeVinValues/{vin}?format=json", headers={"User-Agent": "MegaParts-catalog/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=VPIC_TIMEOUT) as response:
            row = (json.load(response).get("Results") or [{}])[0]
    except (OSError, ValueError):
        return None
    return {key: row.get(key) or None for key in VPIC_FIELDS}


def vpic_car(row: dict) -> dict | None:
    """The car in a vPIC answer, when vPIC decoded the VIN clean and names the model."""
    if (row.get("ErrorCode") or "").strip() != "0" or not row.get("Model"):
        return None
    level = (row.get("ElectrificationLevel") or "").upper()
    fuel = "ELECTRIC" if level.startswith("BEV") else "HYBRID" if "HEV" in level else _code(row.get("FuelTypePrimary"), _FUELS)
    trim = " ".join(dict.fromkeys(filter(None, (row.get("Trim"), row.get("Series"))))) or None
    return {
        "make": display_name(row.get("Make")), "model": row["Model"].strip(),
        "model_year": _integer(row.get("ModelYear")), "trim": trim,
        "body": _code(row.get("BodyClass"), _BODIES), "engine_l": _number(row.get("DisplacementL")),
        "cylinders": _integer(row.get("EngineCylinders")), "fuel": fuel,
        "drive": _code(row.get("DriveType"), _DRIVES),
        "transmission": _code(row.get("TransmissionStyle"), _TRANSMISSIONS),
        "plant_country": VPIC_COUNTRIES.get((row.get("PlantCountry") or "").upper()),
    }


# ---------- The site's own cars ----------

_words = lambda value: re.findall(r"[0-9a-z]+", (value or "").lower())


def site_car(session: Session, make: str | None, model: str | None, year: int | None,
             vehicle_id: str | None = None) -> dict | None:
    """The car in the site's catalogue for this make and model ("Malibu Hybrid" is a Malibu),
    and its generation when the year settles it. None when the site has no such car."""
    if vehicle_id:
        vehicle = session.get(Vehicle, vehicle_id)
        return {"make": vehicle.make, "model": vehicle.model, "vehicle_id": vehicle.id} if vehicle else None
    makes = {word.strip().lower() for word in (make or "").split(",") if word.strip()}
    wanted = _words(model)
    if not makes or not wanted:
        return None
    vehicles = [
        vehicle for vehicle in session.scalars(select(Vehicle).where(func.lower(Vehicle.make).in_(makes)))
        if _words(vehicle.model) and wanted[: len(_words(vehicle.model))] == _words(vehicle.model)
    ]
    if not vehicles:
        return None
    longest = max(len(_words(vehicle.model)) for vehicle in vehicles)
    vehicles = [vehicle for vehicle in vehicles if len(_words(vehicle.model)) == longest]
    first = vehicles[0]
    in_year = [
        vehicle for vehicle in vehicles
        if year and vehicle.year_from and vehicle.year_from <= year <= (vehicle.year_to or 9999)
    ]
    return {"make": first.make, "model": first.model, "vehicle_id": in_year[0].id if len(in_year) == 1 else None}


def site_choices(session: Session, result: VinResult) -> list[dict]:
    """The site's cars this maker could be, for "pick your car": same maker code, or same make.

    Cars with the most parts first: those are the common ones (Nexia, Damas, Cobalt for UzAuto).
    """
    makes = {word.strip().lower() for word in (result.make or "").split(",") if word.strip()}
    parts = func.count(func.distinct(Fitment.product_id))
    query = (
        select(Vehicle.make, Vehicle.model)
        .outerjoin(Fitment, Fitment.vehicle_id == Vehicle.id)
        .where((Vehicle.vin_wmi == result.vin[:3]) | func.lower(Vehicle.make).in_(makes or {""}))
        .group_by(Vehicle.make, Vehicle.model)
        .order_by(parts.desc(), Vehicle.make, Vehicle.model)
    )
    return [{"make": make, "model": model} for make, model in session.execute(query).all()]


# ---------- Identifying the car ----------


@dataclass
class CarAnswer:
    vin: str
    found: bool = False
    # VPIC, PATTERN, CUSTOMER or PAID: who said what the car is.
    source: str | None = None
    # How it was found for this request, for the free-decode share: CACHE, VPIC, PATTERN, NONE.
    decoded_by: str = "NONE"
    # CONFIRMED (two or more sources agree), LIKELY (one source).
    confidence: str | None = None
    make: str | None = None
    model: str | None = None
    model_year: int | None = None
    trim: str | None = None
    body: str | None = None
    engine_l: Decimal | None = None
    cylinders: int | None = None
    fuel: str | None = None
    drive: str | None = None
    transmission: str | None = None
    plant_country: str | None = None
    confirmed: bool = False
    site_car: dict | None = None
    choices: list[dict] = field(default_factory=list)
    # Layer 3: the exact build when we have it, and whether the customer may ask for it.
    build: dict | None = None
    build_available: bool = False

    @property
    def label(self) -> str:
        return " ".join(filter(None, (self.make, self.model, self.trim, str(self.model_year or "") or None)))


_CAR_FIELDS = ("make", "model", "model_year", "trim", "body", "engine_l", "cylinders", "fuel", "drive",
               "transmission", "plant_country")


def _from_cache(answer: CarAnswer, cached: VinCar) -> None:
    for name in _CAR_FIELDS:
        setattr(answer, name, getattr(cached, name))
    answer.found, answer.source, answer.confirmed = True, cached.source, bool(cached.confirmed)
    answer.confidence = "CONFIRMED" if cached.source in ("VPIC", "PAID") or cached.confirmed else "LIKELY"


def _pattern(session: Session, vin: str) -> tuple[VdsPattern | None, bool]:
    """The best pattern for this VIN, and whether position 10 matched too."""
    key = pattern_key(vin)
    best = lambda rows: max(rows, key=lambda row: (row.votes, row.updated_at or datetime.min.replace(tzinfo=UTC)), default=None)
    voted = VdsPattern.votes > 0
    exact = best(session.scalars(select(VdsPattern).where(VdsPattern.key == key, voted)).all())
    if exact is not None:
        return exact, True
    return best(session.scalars(select(VdsPattern).where(VdsPattern.key.startswith(key[:8]), voted)).all()), False


def identify(session: Session, result: VinResult, *, use_vpic: bool = True,
             lookup_id: int | None = None) -> CarAnswer:
    """Model and engine for a valid VIN: the cache, then vPIC, then our patterns."""
    vin = result.vin
    answer = CarAnswer(vin=vin)
    cached = session.get(VinCar, vin)
    if cached is not None and cached.model:
        _from_cache(answer, cached)
        answer.decoded_by = "CACHE"
    elif use_vpic and not (cached and cached.vpic_checked):
        row = fetch_vpic(vin)
        if row is not None:
            cached = cached or session.merge(VinCar(vin=vin, vpic_checked=False, confirmed=False))
            cached.vpic_checked, cached.vpic_raw = True, row
            car = vpic_car(row)
            if car:
                for name, value in car.items():
                    setattr(cached, name, value)
                cached.source = "VPIC"
                _from_cache(answer, cached)
                answer.decoded_by = "VPIC"
            session.commit()
    if not answer.found:
        pattern, exact = _pattern(session, vin)
        if pattern is not None:
            answer.found, answer.source, answer.decoded_by = True, "PATTERN", "PATTERN"
            answer.confidence = "CONFIRMED" if pattern.votes >= 2 and exact else "LIKELY"
            for name in ("make", "model", "trim", "body", "engine_l", "fuel"):
                setattr(answer, name, getattr(pattern, name))
            same_year = exact and pattern.year_from and pattern.year_from == pattern.year_to
            answer.model_year = pattern.year_from if same_year else (result.model_year if result.year_trusted else None)
            answer.site_car = site_car(session, pattern.make, pattern.model, answer.model_year, pattern.vehicle_id)
    if answer.found and answer.site_car is None:
        vehicle_id = cached.vehicle_id if cached is not None and answer.source != "PATTERN" else None
        answer.site_car = site_car(session, answer.make, answer.model, answer.model_year, vehicle_id)
    if not answer.found:
        answer.model_year = result.model_year if result.year_trusted else None
        answer.choices = site_choices(session, result)
    if lookup_id is not None:
        lookup = session.get(VinLookup, lookup_id)
        if lookup is not None and lookup.vin == vin:
            lookup.decoded_by, lookup.model = answer.decoded_by, answer.model
            session.commit()
    from app.vin_paid import attach_build  # layer 3 builds on this module

    attach_build(session, result, answer)
    return answer


# ---------- Learning from customers ----------


SEED_FILE = DATA_DIR / "vds_seed.csv"


def read_pattern_seed() -> list[dict]:
    """Patterns from VIN lists staff were given, as vds_patterns rows (source FILE): positions
    1–8 plus 10, the car, its site generation, and how many VINs in the lists showed it (votes).
    Only the patterns are kept in the repository, not the VINs."""
    with SEED_FILE.open(encoding="utf-8", newline="") as handle:
        return [
            {"key": row["key"], "make": row["make"], "model": row["model"],
             "engine_l": Decimal(row["engine_l"]) if row["engine_l"] else None,
             "year_from": int(row["year"]), "year_to": int(row["year"]),
             "vehicle_id": row["vehicle_id"] or None, "votes": int(row["votes"]), "sources": "FILE"}
            for row in csv.DictReader(handle)
        ]


def learn(session: Session, vin: str, car: dict, source: str, *, vote: bool = True) -> VdsPattern:
    """A vote for "this pattern is this car" (paid lookups and staff seeds vote too)."""
    key = pattern_key(vin)
    pattern = session.scalar(select(VdsPattern).where(
        VdsPattern.key == key, VdsPattern.make == car["make"], VdsPattern.model == car["model"]
    ))
    if pattern is None:
        pattern = VdsPattern(key=key, make=car["make"], model=car["model"], votes=0)
        session.add(pattern)
    for name in ("trim", "body", "engine_l", "fuel", "vehicle_id"):
        if car.get(name) and not getattr(pattern, name):
            setattr(pattern, name, car[name])
    year = car.get("model_year")
    if year:
        pattern.year_from = min(filter(None, (pattern.year_from, year)))
        pattern.year_to = max(filter(None, (pattern.year_to, year)))
    if vote:
        pattern.votes = (pattern.votes or 0) + 1
    pattern.sources = ",".join(sorted({*filter(None, (pattern.sources or "").split(",")), source}))
    return pattern


def confirm(session: Session, result: VinResult, *, correct: bool, session_id: str | None,
            make: str | None = None, model: str | None = None, model_year: int | None = None,
            vehicle_id: str | None = None) -> CarAnswer:
    """"Is this your car?" Yes keeps what was shown; no (or nothing shown) takes the customer's car."""
    vin = result.vin
    shown = identify(session, result, use_vpic=False)
    if vehicle_id:
        vehicle = session.get(Vehicle, vehicle_id)
        if vehicle is None:
            raise ValueError("Unknown car")
        make, model = vehicle.make, vehicle.model
    if correct and shown.found:
        car = {name: getattr(shown, name) for name in _CAR_FIELDS}
        car["vehicle_id"] = (shown.site_car or {}).get("vehicle_id")
    elif make and model:
        car = {"make": make.strip(), "model": model.strip(), "model_year": model_year, "vehicle_id": vehicle_id}
    else:
        raise ValueError("Tell us the make and model")
    key = pattern_key(vin)
    voted_on_vpic = shown.source in ("VPIC", "PAID")
    # Each customer counts once per pattern, however often they answer.
    first_answer = not session_id or not session.scalar(select(func.count(VinFeedback.id)).where(
        VinFeedback.pattern_key == key, VinFeedback.session_id == session_id
    ))
    # A "no" takes a vote off the pattern that guessed wrong.
    wrong = _pattern(session, vin)[0] if not correct and shown.source == "PATTERN" and first_answer else None
    if wrong is not None and (wrong.make, wrong.model) != (car["make"], car["model"]):
        wrong.votes = max(0, wrong.votes - 1)
    # vPIC and paid answers are facts about this VIN; a customer's own car only adds a pattern.
    if not voted_on_vpic or correct:
        learn(session, vin, car, "CUSTOMER", vote=first_answer)
    cached = session.get(VinCar, vin) or session.merge(VinCar(vin=vin, vpic_checked=False, confirmed=False))
    if correct and voted_on_vpic:
        cached.confirmed = True
    elif cached.source not in ("VPIC", "PAID"):
        for name in _CAR_FIELDS:
            setattr(cached, name, car.get(name))
        cached.source, cached.confirmed, cached.vehicle_id = "CUSTOMER", True, car.get("vehicle_id")
    session.add(VinFeedback(
        vin=vin, pattern_key=key, session_id=session_id, shown_source=shown.source if shown.found else "NONE",
        shown_car=shown.label or None, correct=correct if shown.found else None, make=car["make"],
        model=car["model"], model_year=car.get("model_year"), vehicle_id=car.get("vehicle_id"),
    ))
    session.commit()
    answer = identify(session, result, use_vpic=False)
    if not (correct or answer.source == "CUSTOMER"):
        # The customer's own car, even where vPIC said otherwise for this VIN.
        answer = CarAnswer(vin=vin, found=True, source="CUSTOMER", decoded_by="NONE", confidence="LIKELY",
                           confirmed=True, make=car["make"], model=car["model"], model_year=model_year)
        from app.vin_paid import attach_build

        attach_build(session, result, answer)
    if answer.site_car is None or vehicle_id:
        answer.site_car = site_car(session, answer.make, answer.model, answer.model_year, car.get("vehicle_id"))
    return answer


# ---------- API ----------

settings = get_settings()
router = APIRouter(prefix=settings.api_prefix, tags=["VIN"])
admin_router = APIRouter(prefix="/api/admin/vin", tags=["VIN"])
SessionDep = Annotated[Session, Depends(get_session)]


class CarOut(BaseModel):
    vin: str
    found: bool
    source: str | None
    decoded_by: str
    confidence: str | None
    make: str | None
    model: str | None
    model_year: int | None
    trim: str | None
    body: str | None
    engine_l: Decimal | None
    cylinders: int | None
    fuel: str | None
    drive: str | None
    transmission: str | None
    plant_country: str | None
    confirmed: bool
    site_car: dict | None
    choices: list[dict]
    build: dict | None = None
    build_available: bool = False


class CarIn(BaseModel):
    vin: str = Field(max_length=60)
    session_id: str | None = Field(default=None, max_length=100)
    lookup_id: int | None = None


class ConfirmIn(BaseModel):
    vin: str = Field(max_length=60)
    session_id: str | None = Field(default=None, max_length=100)
    correct: bool
    make: str | None = Field(default=None, max_length=120)
    model: str | None = Field(default=None, max_length=200)
    model_year: int | None = Field(default=None, ge=1950, le=2100)
    vehicle_id: str | None = Field(default=None, max_length=64)


def _valid(session: Session, raw: str) -> VinResult:
    result = decode(session, raw, save=False)
    if not result.valid:
        raise HTTPException(status_code=422, detail=f"Not a valid VIN ({result.problem})")
    return result


@router.post("/vin/car", response_model=CarOut)
def find_car(payload: CarIn, session: SessionDep) -> CarOut:
    """Layer 2 for a VIN the customer entered (its layer 1 attempt is `lookup_id`)."""
    answer = identify(session, _valid(session, payload.vin), lookup_id=payload.lookup_id)
    return CarOut(**asdict(answer))


@router.post("/vin/confirm", response_model=CarOut)
def confirm_car(payload: ConfirmIn, session: SessionDep) -> CarOut:
    try:
        answer = confirm(
            session, _valid(session, payload.vin), correct=payload.correct, session_id=payload.session_id,
            make=payload.make, model=payload.model, model_year=payload.model_year, vehicle_id=payload.vehicle_id,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return CarOut(**asdict(answer))


@admin_router.get("/stats")
def vin_stats(session: SessionDep) -> dict:
    """Per month: VINs typed, valid, and the share decoded free (cache, vPIC, our patterns)."""
    rows = session.execute(select(VinLookup.created_at, VinLookup.valid, VinLookup.decoded_by)).all()
    months: dict[str, Counter] = defaultdict(Counter)
    for created, valid, decoded_by in rows:
        month = months[created.strftime("%Y-%m")]
        month["entered"] += 1
        month["valid"] += bool(valid)
        if decoded_by:
            month["identified"] += 1
            month[decoded_by] += 1
    report = []
    for month, counts in sorted(months.items(), reverse=True):
        free = counts["CACHE"] + counts["VPIC"] + counts["PATTERN"]
        report.append({
            "month": month, "entered": counts["entered"], "valid": counts["valid"],
            "identified": counts["identified"], "cache": counts["CACHE"], "vpic": counts["VPIC"],
            "pattern": counts["PATTERN"], "none": counts["NONE"],
            "free_share": round(100 * free / counts["identified"]) if counts["identified"] else None,
        })
    problems = session.execute(
        select(VinLookup.problem, func.count()).where(VinLookup.problem.is_not(None)).group_by(VinLookup.problem)
    ).all()
    unknown = session.execute(
        select(VinLookup.wmi, func.count())
        .where(VinLookup.valid.is_(True), VinLookup.make.is_(None))
        .group_by(VinLookup.wmi).order_by(func.count().desc()).limit(15)
    ).all()
    patterns = session.execute(select(VdsPattern.votes)).scalars().all()
    feedback = session.execute(
        select(VinFeedback.created_at, VinFeedback.vin, VinFeedback.shown_source, VinFeedback.shown_car,
               VinFeedback.correct, VinFeedback.make, VinFeedback.model, VinFeedback.model_year)
        .order_by(VinFeedback.id.desc()).limit(30)
    ).all()
    return {
        "months": report,
        "problems": {problem: count for problem, count in problems},
        "unknown_makers": [{"wmi": wmi, "count": count} for wmi, count in unknown],
        "patterns": {"confirmed": sum(votes >= 2 for votes in patterns), "likely": sum(votes == 1 for votes in patterns)},
        "feedback": [
            {"created_at": row[0], "vin": row[1], "shown_source": row[2], "shown_car": row[3],
             "correct": row[4], "car": " ".join(filter(None, (row[5], row[6], str(row[7] or "") or None)))}
            for row in feedback
        ],
    }
