"""The exact build of a car: layer 3 of the VIN decoder plan (docs/vin-decoder.md).

Rented from 17vin.com: API 3001, the VIN decoder, gives the maker's catalogue for the car (its
`epc`, which layer 4 asks for parts with), engine and gearbox codes, build date and the maker's
own option list. Each answer is kept for good in vin_builds, so a car is paid for once. Its model
and engine also go to vin_cache and vote for the VIN pattern (layer 2), so the next car with the
same pattern is decoded free.

Money is spent only when a customer asks for the exact build of an imported car:
- never for an invalid VIN (layer 1) or a local car (UzAuto: customers pick it from the menu);
- never twice for one VIN; a VIN the provider doesn't know is asked again after a month;
- at most VIN17_DAILY_LIMIT lookups a day for the whole site, VIN17_VISITOR_DAILY_LIMIT per visitor.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from hashlib import md5
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_session
from app.models import VinBuild, VinCar, VinPaidCall
from app.vin import VinResult, display_name
from app.vin_cars import (
    _BODIES,
    _DRIVES,
    _FUELS,
    _TRANSMISSIONS,
    CarAnswer,
    CarOut,
    _code,
    _integer,
    _number,
    _valid,
    _words,
    identify,
    learn,
)

PROVIDER = "17VIN"
TIMEOUT = 20
# A VIN the provider didn't know is asked again after this long (its data grows).
RETRY_AFTER = timedelta(days=30)
# Local cars are picked from the menu; the provider is for imports.
LOCAL_COUNTRIES = {"UZ"}
# The provider's status codes (API 2002).
_STATUSES = {1: "FOUND", 0: "NO_DATA", 1003: "UNSUPPORTED", 1002: "ACCOUNT", 1004: "ACCOUNT", 1005: "ACCOUNT"}
KEPT = ("FOUND", "NO_DATA", "UNSUPPORTED")

# The provider's Chinese words → our codes, where it gives no English.
_ZH_BODIES = (
    ("MINIVAN", ("mpv",)), ("SUV", ("suv",)), ("PICKUP", ("皮卡",)), ("WAGON", ("旅行",)),
    ("HATCHBACK", ("两厢",)), ("SEDAN", ("三厢",)), ("COUPE", ("跑车", "双门")),
)
_ZH_DRIVES = (("AWD", ("四驱", "全驱")), ("FWD", ("前驱",)), ("RWD", ("后驱",)))
_ZH_TRANSMISSIONS = (
    ("CVT", ("无级",)), ("DCT", ("双离合",)), ("MANUAL", ("手动",)), ("AUTOMATIC", ("自动", "手自一体")),
)
_ZH_FUELS = (
    ("ELECTRIC", ("纯电",)), ("HYBRID", ("混合", "混动")), ("DIESEL", ("柴油",)),
    ("GAS", ("天然气", "液化")), ("PETROL", ("汽油",)),
)

settings = get_settings()


def configured() -> bool:
    return bool(settings.vin17_user and settings.vin17_password)


def signed_url(path: str) -> str:
    """17vin signs every request (API 1003): token = md5(md5(user) + md5(password) + path and
    query). The password itself is never sent."""
    digest = lambda text: md5(text.encode()).hexdigest()
    token = digest(digest(settings.vin17_user) + digest(settings.vin17_password) + path)
    joiner = "&" if "?" in path else "?"
    user = urllib.parse.quote(settings.vin17_user, safe="")
    return f"{settings.vin17_url.rstrip('/')}{path}{joiner}user={user}&token={token}"


def fetch_17vin(path: str) -> dict | None:
    """The provider's answer, or None when it can't be reached. The URL carries the token, so it
    is never logged."""
    request = urllib.request.Request(signed_url(path), headers={"User-Agent": "MegaParts-catalog/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            answer = json.load(response)
    except (OSError, ValueError):
        return None
    return answer if isinstance(answer, dict) else None


# ---------- Reading the provider's answer ----------


def _text(value) -> str | None:
    text = str(value).strip() if value is not None else ""
    return text or None


def _litres(value) -> object:
    match = re.search(r"\d+(?:\.\d+)?", str(value or ""))
    return _number(match.group()) if match else None


def _either(english, chinese, table, zh_table) -> str | None:
    return _code(english, table) or _code(chinese, zh_table)


def build_from(data: dict, result: VinResult) -> dict:
    """Our fields from a 3001 answer. `model_list` is the provider's standard list; when it is
    empty, `model_import_list` (less reliable). `model_original_epc_list` is the maker's own
    option list, kept as it is."""
    models = data.get("model_list") or []
    first = models[0] if models else {}
    imported = {} if models else ((data.get("model_import_list") or [{}])[0] or {})
    original = (data.get("model_original_epc_list") or [{}])[0] or {}
    attributes = [item for item in original.get("CarAttributes") or [] if isinstance(item, dict)]
    english = [item for item in attributes if (item.get("Language") or "").lower() == "en"] or attributes
    options = [
        {"name": _text(item.get("Col_name")), "value": _text(item.get("Col_value")),
         "major": str(item.get("IsMajorAttribute")).lower() in ("true", "1")}
        for item in english if _text(item.get("Col_name")) and _text(item.get("Col_value"))
    ]
    model_code = next((item["value"] for item in options if re.search(r"model code|type code", item["name"], re.IGNORECASE)), None)
    make = _text(first.get("Brand_en")) or _text(imported.get("Make_en")) or result.make
    if make and make.isupper():
        make = display_name(make)
    body_text = first.get("Body_type")
    build_date = str(data.get("build_date") or "")
    return {
        # One model, or the provider says it matched exactly: safe to teach layer 2.
        "exact": data.get("matching_mode") == "exact_match" or len(models) == 1,
        "epc": _text(data.get("epc")),
        "epc_id": _text(data.get("epc_id")),
        "make": make,
        "model": _text(first.get("Model_en")) or _text(first.get("Series_en")) or _text(imported.get("Model_en")),
        "model_year": _integer(first.get("Model_year")) or _integer(data.get("model_year_from_vin")),
        "trim": _text(first.get("Sales_version_en")) or _text(imported.get("Trim_en")),
        "description": _text(first.get("Model_detial_en")),
        "body": _code(body_text, _ZH_BODIES) or _code(body_text, _BODIES) or _code(imported.get("Body_style_en"), _BODIES),
        "engine_code": _text(first.get("Engine_no_en")) or _text(first.get("Engine_no")),
        "engine_l": _litres(first.get("Cc") or imported.get("Cc_en")),
        "fuel": _either(first.get("Fule_type_en"), first.get("Fuel_type"), _FUELS, _ZH_FUELS),
        "drive": _either(first.get("Driving_mode_en") or imported.get("Driveline_en"), first.get("Driving_mode"), _DRIVES, _ZH_DRIVES),
        "transmission": _either(
            first.get("Transmission_detail_en") or imported.get("Transmission_en"), first.get("Transmission_detail"),
            _TRANSMISSIONS, _ZH_TRANSMISSIONS,
        ),
        "transmission_text": _text(first.get("Transmission_detail_en")) or _text(imported.get("Transmission_en")),
        "transmission_code": _text(first.get("Trans_code")),
        "chassis_code": _text(first.get("Chassis_code")),
        "model_code": model_code,
        "build_date": build_date if re.fullmatch(r"\d{6}", build_date) else None,
        "options": options,
    }


_BUILD_FIELDS = (
    "exact", "epc", "epc_id", "make", "model", "model_year", "trim", "description", "body", "engine_code",
    "engine_l", "fuel", "drive", "transmission", "transmission_text", "transmission_code", "chassis_code",
    "model_code", "build_date", "options",
)
_TAUGHT = ("make", "model", "model_year", "trim", "body", "engine_l", "fuel", "drive", "transmission")


def _same_car(make: str | None, model: str | None, other_make: str | None, other_model: str | None) -> bool:
    """"E-Class" and "E-Class E 200" are the same car; "C-Class" is not."""
    words, other = _words(model), _words(other_model)
    shorter = min(len(words), len(other))
    return (make or "").lower() == (other_make or "").lower() and bool(shorter) and words[:shorter] == other[:shorter]


def _teach(session: Session, vin: str, build: VinBuild) -> None:
    """A paid answer is a fact about this VIN: it fills the cache (vPIC's answer for US cars
    stays) and votes for its pattern, so the next car like it is decoded free."""
    if not (build.exact and build.make and build.model):
        return
    car = {name: getattr(build, name) for name in _TAUGHT}
    cached = session.get(VinCar, vin) or session.merge(VinCar(vin=vin, vpic_checked=False, confirmed=False))
    if cached.source != "VPIC":
        agrees = cached.source == "CUSTOMER" and _same_car(cached.make, cached.model, build.make, build.model)
        for name, value in car.items():
            setattr(cached, name, value)
        cached.cylinders = None
        cached.source, cached.confirmed = "PAID", agrees
        if not agrees:
            cached.vehicle_id = None
    learn(session, vin, car, "PAID")


# ---------- Spending money ----------


class PaidLookupRefused(Exception):
    """NOT_AVAILABLE (not configured, or a local car), LIMIT (daily limit) or PROVIDER (it failed)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _age(moment: datetime | None) -> timedelta:
    if moment is None:
        return timedelta.max
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return datetime.now(UTC) - moment


def available(result: VinResult, build: VinBuild | None) -> bool:
    """Whether a customer may ask the provider about this VIN now."""
    if not (configured() and result.valid and result.vin) or result.country in LOCAL_COUNTRIES:
        return False
    return build is None or (build.status != "FOUND" and _age(build.updated_at) > RETRY_AFTER)


def calls_since(session: Session, since: datetime, session_id: str | None = None) -> int:
    query = select(func.count(VinPaidCall.id)).where(VinPaidCall.created_at >= since)
    if session_id is not None:
        query = query.where(VinPaidCall.session_id == session_id)
    return session.scalar(query) or 0


def exact_build(session: Session, result: VinResult, *, session_id: str) -> VinBuild:
    """The exact build of this VIN: from vin_builds when we have it, else one paid lookup."""
    build = session.get(VinBuild, result.vin)
    if build is not None and build.status == "FOUND":
        return build
    if not available(result, build):
        if build is not None:
            return build
        raise PaidLookupRefused("NOT_AVAILABLE")
    day_ago = datetime.now(UTC) - timedelta(days=1)
    if calls_since(session, day_ago) >= settings.vin17_daily_limit or \
            calls_since(session, day_ago, session_id) >= settings.vin17_visitor_daily_limit:
        raise PaidLookupRefused("LIMIT")

    answer = fetch_17vin(f"/?vin={result.vin}")
    code = answer.get("code") if answer is not None else None
    code = int(code) if isinstance(code, (int, str)) and str(code).lstrip("-").isdigit() else None
    status = "OFFLINE" if answer is None else _STATUSES.get(code, "ERROR")
    data = answer.get("data") if status == "FOUND" else None
    if status == "FOUND" and not (isinstance(data, dict) and (data.get("epc") or data.get("model_list") or data.get("model_original_epc_list") or data.get("model_import_list"))):
        status = "NO_DATA"
    session.add(VinPaidCall(vin=result.vin, session_id=session_id, provider=PROVIDER, endpoint="3001", code=code, status=status))
    if status not in KEPT:
        session.commit()
        raise PaidLookupRefused("PROVIDER")

    if build is None:
        build = VinBuild(vin=result.vin, provider=PROVIDER)
        session.add(build)
    fields = build_from(data, result) if status == "FOUND" else {}
    for name in _BUILD_FIELDS:
        setattr(build, name, fields.get(name, False if name == "exact" else None))
    build.status, build.raw, build.updated_at = status, answer, datetime.now(UTC)
    if status == "FOUND":
        _teach(session, result.vin, build)
    session.commit()
    return build


# ---------- What the storefront shows ----------


def build_view(build: VinBuild | None) -> dict | None:
    if build is None:
        return None
    if build.status != "FOUND":
        return {"status": build.status}
    view = {name: getattr(build, name) for name in _BUILD_FIELDS if name not in ("epc", "epc_id")}
    # "2.0", as the car's own engine_l is sent, so the card shows "2,0 L" and not "2 L".
    view["engine_l"] = str(build.engine_l) if build.engine_l is not None else None
    return {"status": "FOUND", **view}


def attach_build(session: Session, result: VinResult, answer: CarAnswer) -> None:
    """Layer 2's answer gets the exact build when we have it, or says whether it can be asked."""
    build = session.get(VinBuild, result.vin)
    answer.build = build_view(build)
    answer.build_available = available(result, build)


# ---------- API ----------

router = APIRouter(prefix=settings.api_prefix, tags=["VIN"])
admin_router = APIRouter(prefix="/api/admin/vin", tags=["VIN"])
SessionDep = Annotated[Session, Depends(get_session)]
_REFUSALS = {"NOT_AVAILABLE": 409, "LIMIT": 429, "PROVIDER": 502}


class BuildIn(BaseModel):
    vin: str = Field(max_length=60)
    session_id: str = Field(min_length=1, max_length=100)


@router.post("/vin/build", response_model=CarOut)
def find_build(payload: BuildIn, session: SessionDep) -> CarOut:
    """The customer asked for the exact build: one paid lookup, unless we already have it."""
    result = _valid(session, payload.vin)
    try:
        exact_build(session, result, session_id=payload.session_id)
    except PaidLookupRefused as refused:
        raise HTTPException(status_code=_REFUSALS[refused.reason], detail=refused.reason) from None
    return CarOut(**asdict(identify(session, result, use_vpic=False)))


@admin_router.get("/paid")
def paid_stats(session: SessionDep) -> dict:
    """Paid lookups per month and their estimated cost, today's count against the limit, and
    the latest failure when the provider refused or couldn't be reached today."""
    months: dict[str, Counter] = defaultdict(Counter)
    for created, status in session.execute(select(VinPaidCall.created_at, VinPaidCall.status)).all():
        month = months[created.strftime("%Y-%m")]
        month["calls"] += 1
        month[status] += 1
    day_ago = datetime.now(UTC) - timedelta(days=1)
    problem = session.execute(
        select(VinPaidCall.created_at, VinPaidCall.status, VinPaidCall.code)
        .where(VinPaidCall.created_at >= day_ago, VinPaidCall.status.not_in(KEPT))
        .order_by(VinPaidCall.id.desc()).limit(1)
    ).first()
    return {
        "configured": configured(),
        "price": settings.vin17_price,
        "daily_limit": settings.vin17_daily_limit,
        "visitor_daily_limit": settings.vin17_visitor_daily_limit,
        "today": calls_since(session, day_ago),
        "builds": session.scalar(select(func.count()).select_from(VinBuild).where(VinBuild.status == "FOUND")) or 0,
        "problem": {"created_at": problem[0], "status": problem[1], "code": problem[2]} if problem else None,
        "months": [
            {"month": month, "calls": counts["calls"], "found": counts["FOUND"],
             "not_found": counts["NO_DATA"] + counts["UNSUPPORTED"],
             "failed": counts["ACCOUNT"] + counts["ERROR"] + counts["OFFLINE"],
             "cost": round(counts["FOUND"] * settings.vin17_price, 2)}
            for month, counts in sorted(months.items(), reverse=True)
        ],
    }


@admin_router.post("/paid/balance")
def paid_balance() -> dict:
    """The account's remaining balance (API 1002)."""
    if not configured():
        raise HTTPException(status_code=409, detail="Set VIN17_USER and VIN17_PASSWORD in .env first")
    answer = fetch_17vin("/?action=myapicount")
    if answer is None:
        raise HTTPException(status_code=502, detail="17vin could not be reached")
    code = answer.get("code")
    if str(code) != "1":
        raise HTTPException(status_code=502, detail=f"17vin refused (code {code}): {answer.get('msg') or ''}".strip())
    row = (answer.get("data") or [{}])[0] or {}
    balance = _text(row.get("Count"))
    # 17vin answers in Chinese: "余额:280.63元" is "balance: 280.63 yuan"; -1 means unlimited.
    money = re.fullmatch(r"余额[:：]\s*(-?[\d.]+)\s*元", balance or "")
    if money:
        balance = f"{money.group(1)} yuan"
    elif balance == "-1":
        balance = "unlimited until the account expires"
    return {"balance": balance, "remark": _text(row.get("Remark"))}
