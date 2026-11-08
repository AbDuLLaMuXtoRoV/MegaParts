"""VIN rules: layer 1 of the VIN decoder plan (docs/vin-decoder.md).

What a VIN says by itself, with no paid service: whether it is well formed, the maker and
country (positions 1–3, the WMI), and for some markets the model year (position 10).

    1–3 maker and country · 4–8 model, body, engine · 9 check digit · 10 model year
    11 factory · 12–17 serial number

Maker codes come from NHTSA vPIC (US government data, public domain) plus codes vPIC lacks
(UzAuto, China-market and CIS makers), loaded into the `wmi` table from app/data/. Every VIN a
customer enters is saved in `vin_lookups`, valid or not, so staff see what people mistype and
which maker codes are missing.

    python -m app.vin check answer-key.csv   # measure against VINs with known answers
    python -m app.vin load-wmi               # reload the maker codes from app/data/
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_session
from app.models import ManufacturerCode, VinLookup

DATA_DIR = Path(__file__).parent / "data"
WMI_FILES = ("wmi_vpic.csv", "wmi_extra.csv")

# Position 9: each character's value times its position's weight, summed, modulo 11 (10 = X).
_VALUES = {**{str(digit): digit for digit in range(10)}, **dict(zip(
    "ABCDEFGHJKLMNPRSTUVWXYZ",
    (1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 7, 9, 2, 3, 4, 5, 6, 7, 8, 9), strict=True))}
_WEIGHTS = (8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2)
_FORMAT = re.compile(r"[A-HJ-NPR-Z0-9]{17}")
# Position 10 repeats every 30 years: A = 1980/2010, …, Y = 2000/2030, 1–9 = 2001–2009/2031–2039.
_YEAR_CODES = "ABCDEFGHJKLMNPRSTVWXY123456789"

# Cars built for these markets always carry a check digit, so a wrong one is a typo. Elsewhere
# (most European cars) position 9 may be anything, and a mismatch is only a warning.
CHECK_DIGIT_COUNTRIES = {"US", "CA", "CN"}
# Markets whose position 10 is reliably the model year; European makers use it for other things.
YEAR_COUNTRIES = {"US", "CA", "CN", "KR"}

# ISO 3780: the country a maker code belongs to, by its first two characters. The second
# character runs A–Z (without I, O, Q), then 1–9 and 0. Only ranges we are sure of are listed;
# a code outside them still decodes, its country comes from the `wmi` table or stays unknown.
_SECOND = "ABCDEFGHJKLMNPRSTUVWXYZ1234567890"
_COUNTRY_RANGES = (
    ("AA", "AH", "ZA"), ("JA", "J0", "JP"), ("KF", "KK", "IL"), ("KL", "KR", "KR"),
    ("LA", "L0", "CN"), ("MA", "ME", "IN"), ("MF", "MK", "ID"), ("ML", "MR", "TH"),
    ("NA", "NE", "IR"), ("NL", "NR", "TR"), ("PA", "PE", "PH"), ("PF", "PK", "SG"),
    ("PL", "PR", "MY"), ("RF", "RK", "TW"), ("RL", "RR", "VN"), ("SA", "SM", "GB"),
    ("SN", "ST", "DE"), ("SU", "SZ", "PL"), ("TA", "TH", "CH"), ("TJ", "TP", "CZ"),
    ("TR", "TV", "HU"), ("TW", "T1", "PT"), ("UU", "UZ", "RO"), ("U5", "U7", "SK"),
    ("VA", "VE", "AT"), ("VF", "VR", "FR"), ("VS", "VW", "ES"), ("WA", "W0", "DE"),
    ("XL", "XR", "NL"), ("XS", "XW", "RU"), ("X3", "X0", "RU"), ("YA", "YE", "BE"),
    ("YF", "YK", "FI"), ("YS", "YW", "SE"), ("YX", "Y2", "NO"), ("Y3", "Y5", "BY"),
    ("Y6", "Y0", "UA"), ("ZA", "ZR", "IT"), ("1A", "10", "US"), ("2A", "20", "CA"),
    ("3A", "3W", "MX"), ("4A", "40", "US"), ("5A", "50", "US"), ("6A", "6W", "AU"),
    ("7A", "7E", "NZ"), ("8A", "8E", "AR"), ("9A", "9E", "BR"),
)


def country_of(wmi: str) -> str | None:
    """ISO 3166 country code for a maker code's first two characters, if we know it."""
    if len(wmi) < 2 or wmi[1] not in _SECOND:
        return None
    second = _SECOND.index(wmi[1])
    for start, end, country in _COUNTRY_RANGES:
        if wmi[0] == start[0] and _SECOND.index(start[1]) <= second <= _SECOND.index(end[1]):
            return country
    return None


def clean(raw: str) -> tuple[str, bool]:
    """Upper case, no spaces or dashes. O and I become 0 and 1: a VIN never contains I, O or Q,
    and people type them for 0 and 1. Returns the VIN and whether a letter was changed."""
    text = re.sub(r"[\s\-]+", "", (raw or "").upper())
    fixed = text.replace("O", "0").replace("I", "1")
    return fixed, fixed != text


def check_digit(vin: str) -> str:
    total = sum(_VALUES[char] * weight for char, weight in zip(vin, _WEIGHTS, strict=True))
    remainder = total % 11
    return "X" if remainder == 10 else str(remainder)


def model_year(code: str, today: int | None = None) -> int | None:
    """The latest year a position-10 code can mean that is not after next year."""
    if code not in _YEAR_CODES:
        return None
    latest = (today or datetime.now(UTC).year) + 1
    years = [1980 + _YEAR_CODES.index(code) + 30 * cycle for cycle in range(3)]
    return max(year for year in years if year <= latest)


@dataclass
class VinResult:
    input: str
    vin: str | None = None
    valid: bool = False
    # EMPTY, LENGTH, CHARACTERS or CHECK_DIGIT when the VIN is not accepted.
    problem: str | None = None
    length: int = 0
    corrected: bool = False
    check_digit: str | None = None  # OK or WRONG
    check_digit_required: bool = False
    wmi: str | None = None
    make: str | None = None
    manufacturer: str | None = None
    country: str | None = None
    model_year: int | None = None
    year_trusted: bool = False
    # CHECK_DIGIT (a mismatch where markets do not require one) and UNKNOWN_MAKER.
    warnings: list[str] = field(default_factory=list)
    # The saved attempt in vin_lookups; layer 2 records on it how the car was found.
    lookup_id: int | None = None


def check(raw: str, today: int | None = None) -> VinResult:
    """Everything the VIN says by itself, without the maker table."""
    vin, corrected = clean(raw)
    result = VinResult(input=(raw or "").strip()[:60], corrected=corrected, length=len(vin))
    if not vin:
        result.problem = "EMPTY"
        return result
    if len(vin) != 17:
        result.problem = "LENGTH"
        return result
    if not _FORMAT.fullmatch(vin):
        result.problem = "CHARACTERS"
        return result
    result.vin = vin
    result.wmi = vin[:3]
    result.country = country_of(vin)
    result.check_digit_required = result.country in CHECK_DIGIT_COUNTRIES
    result.check_digit = "OK" if check_digit(vin) == vin[8] else "WRONG"
    if result.check_digit == "WRONG":
        if result.check_digit_required:
            result.problem = "CHECK_DIGIT"
            return result
        result.warnings.append("CHECK_DIGIT")
    result.model_year = model_year(vin[9], today)
    result.year_trusted = result.country in YEAR_COUNTRIES and result.model_year is not None
    result.valid = True
    return result


def _maker(session: Session, vin: str) -> ManufacturerCode | None:
    # Makers of fewer than 1,000 cars a year share a code ending in 9; 12–14 tell them apart.
    keys = [vin[:3] + vin[11:14], vin[:3]] if vin[2] == "9" else [vin[:3]]
    for key in keys:
        maker = session.get(ManufacturerCode, key)
        if maker is not None:
            return maker
    return None


def decode(session: Session, raw: str, *, session_id: str | None = None,
           source: str | None = None, save: bool = True, today: int | None = None) -> VinResult:
    """Check the VIN, read the maker, and save the attempt."""
    result = check(raw, today)
    if result.valid:
        maker = _maker(session, result.vin)
        if maker is None:
            result.warnings.append("UNKNOWN_MAKER")
        else:
            result.wmi = maker.code
            result.make = maker.make
            result.manufacturer = maker.manufacturer
            result.country = maker.country or result.country
            result.year_trusted = result.country in YEAR_COUNTRIES and result.model_year is not None
    if save:
        lookup = VinLookup(
            session_id=session_id, source=source, raw_input=result.input, vin=result.vin,
            valid=result.valid, problem=result.problem, check_digit=result.check_digit,
            wmi=result.wmi, make=result.make, country=result.country,
            model_year=result.model_year if result.year_trusted else None,
        )
        session.add(lookup)
        session.commit()
        result.lookup_id = lookup.id
    return result


def accepted_vin(value: str | None) -> str | None:
    """For VINs sent with reservations and requests: cleaned, or a ValueError a customer reads."""
    if value is None or not value.strip():
        return None
    result = check(value)
    if not result.valid:
        reasons = {
            "LENGTH": f"A VIN has 17 characters; this has {result.length}",
            "CHARACTERS": "A VIN has only Latin letters and digits, never Q",
            "CHECK_DIGIT": "The check digit (9th character) does not match: one character is mistyped",
        }
        raise ValueError(reasons.get(result.problem, "Not a VIN"))
    return result.vin


# ---------- Maker codes ----------


def read_wmi_files() -> list[dict[str, str | None]]:
    """The maker codes from app/data/; a code in a later file replaces the same code earlier."""
    rows: dict[str, dict[str, str | None]] = {}
    for name in WMI_FILES:
        path = DATA_DIR / name
        if not path.exists():
            continue
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                rows[row["code"]] = {key: (value or None) for key, value in row.items()}
    return list(rows.values())


VPIC_API = "https://vpic.nhtsa.dot.gov/api/vehicles"
VPIC_TYPES = ("car", "mpv", "truck", "bus", "incomplete", "low speed")
# vPIC's country names, for codes outside the ISO 3780 ranges above.
VPIC_COUNTRIES = {
    "UNITED STATES (USA)": "US", "CANADA": "CA", "MEXICO": "MX", "GERMANY": "DE", "JAPAN": "JP",
    "SOUTH KOREA": "KR", "CHINA": "CN", "UNITED KINGDOM (UK)": "GB", "FRANCE": "FR", "ITALY": "IT",
    "SPAIN": "ES", "SWEDEN": "SE", "BRAZIL": "BR", "INDIA": "IN", "TURKEY": "TR", "TAIWAN": "TW",
    "THAILAND": "TH", "AUSTRALIA": "AU", "AUSTRIA": "AT", "BELGIUM": "BE", "NETHERLANDS": "NL",
    "CZECHIA": "CZ", "CZECH REPUBLIC": "CZ", "HUNGARY": "HU", "POLAND": "PL", "RUSSIA": "RU",
    "SLOVAKIA": "SK", "SOUTH AFRICA": "ZA", "VIETNAM": "VN", "MALAYSIA": "MY", "INDONESIA": "ID",
    "ARGENTINA": "AR", "SWITZERLAND": "CH", "FINLAND": "FI", "PORTUGAL": "PT", "ROMANIA": "RO",
    "ENGLAND": "GB", "IRELAND": "IE", "NORWAY": "NO", "SAUDI ARABIA": "SA", "SINGAPORE": "SG",
    "UNITED ARAB EMIRATES": "AE", "ISRAEL": "IL", "HONG KONG": "HK", "SERBIA": "RS", "ESTONIA": "EE",
    "COSTA RICA": "CR", "NORTH MACEDONIA": "MK",
}
# Brand spellings that title case gets wrong.
_ACRONYMS = {"BMW", "GMC", "BYD", "MG", "MAN", "DAF", "MINI", "SEAT", "AMC", "LLC", "AG", "GM", "USA",
             "US", "UK", "KTM", "BAIC", "JAC", "FAW", "GAC", "SAIC", "IVECO", "LEVC", "VW", "NIO"}


def display_name(name: str | None) -> str | None:
    """'MERCEDES-BENZ' -> 'Mercedes-Benz', 'BMW AG' -> 'BMW AG', 'HYUNDAI, GENESIS' -> 'Hyundai, Genesis'."""
    if not name:
        return None
    def word(match: re.Match) -> str:
        text = match.group(0)
        return text if text in _ACRONYMS else text.capitalize()
    return re.sub(r"[A-Z][A-Z']*", word, " ".join(name.upper().split()))


def refresh_vpic(cache: Path) -> int:
    """Download vPIC's maker codes (resuming from `cache`) and write app/data/wmi_vpic.csv."""
    import json
    import time
    import urllib.parse
    import urllib.request

    def fetch(url: str) -> dict:
        request = urllib.request.Request(url, headers={"User-Agent": "MegaParts-catalog/1.0"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=90) as response:
                    return json.load(response)
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(5)
        return {}

    cache.mkdir(parents=True, exist_ok=True)
    codes: dict[str, dict] = {}
    for kind in VPIC_TYPES:
        path = cache / f"wmi-{kind.replace(' ', '_')}.json"
        if not path.exists():
            query = urllib.parse.urlencode({"vehicleType": kind, "format": "json"})
            path.write_text(json.dumps(fetch(f"{VPIC_API}/GetWMIsForManufacturer/?{query}")), encoding="utf-8")
        for row in json.loads(path.read_text(encoding="utf-8"))["Results"]:
            entry = codes.setdefault(row["WMI"], {**row, "types": set()})
            entry["types"].add(row["VehicleType"])
    makes_path = cache / "makes.json"
    makes = json.loads(makes_path.read_text(encoding="utf-8")) if makes_path.exists() else {}
    for code in sorted(code for code in codes if len(code) == 3 and code not in makes):
        makes[code] = fetch(f"{VPIC_API}/DecodeWMI/{code}?format=json").get("Results", [])
        makes_path.write_text(json.dumps(makes), encoding="utf-8")
        time.sleep(0.2)

    rows = []
    for code, entry in sorted(codes.items()):
        decoded = makes.get(code) or []
        brands = list(dict.fromkeys(
            part.strip() for item in decoded for part in (item.get("Make") or "").split(",") if part.strip()
        ))
        rows.append({
            "code": code,
            "make": ", ".join(display_name(brand) for brand in brands) or None,
            "manufacturer": display_name(entry["Name"]),
            "country": country_of(code) or VPIC_COUNTRIES.get((entry.get("Country") or "").upper()),
            "vehicle_type": ", ".join(sorted(entry["types"])),
            "source": "VPIC",
            "note": None,
        })
    with (DATA_DIR / "wmi_vpic.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def load_wmi(session: Session) -> int:
    rows = read_wmi_files()
    session.execute(delete(ManufacturerCode))
    session.add_all(ManufacturerCode(**row) for row in rows)
    session.commit()
    return len(rows)


# ---------- API ----------

router = APIRouter(prefix=get_settings().api_prefix, tags=["VIN"])
SessionDep = Annotated[Session, Depends(get_session)]


class VinDecodeIn(BaseModel):
    vin: str = Field(max_length=60)
    session_id: str | None = Field(default=None, max_length=100)
    # Where the VIN was typed: car, reservation, basket, request.
    source: str | None = Field(default=None, max_length=30)
    # False when the site shows a VIN the customer saved earlier: entered once, logged once.
    save: bool = True


class VinDecodeOut(BaseModel):
    input: str
    vin: str | None
    valid: bool
    problem: str | None
    length: int
    corrected: bool
    check_digit: str | None
    check_digit_required: bool
    wmi: str | None
    make: str | None
    manufacturer: str | None
    country: str | None
    model_year: int | None
    year_trusted: bool
    warnings: list[str]
    lookup_id: int | None


@router.post("/vin/decode", response_model=VinDecodeOut)
def decode_vin(payload: VinDecodeIn, session: SessionDep) -> VinDecodeOut:
    result = decode(session, payload.vin, session_id=payload.session_id, source=payload.source,
                    save=payload.save)
    return VinDecodeOut(**asdict(result))


# ---------- Answer key ----------


def _same(left: str | None, right: str | None) -> bool:
    words = lambda value: set(re.findall(r"[A-Z0-9]+", (value or "").upper()))
    return bool(words(left) & words(right))


def _same_model(expected: str | None, found: str | None) -> bool:
    """Every word of the shorter name is in the longer: "X5" = "X5 xDrive30d", "Model Y" != "Model 3"."""
    words = lambda value: re.findall(r"[A-Z0-9]+", (value or "").upper())
    shorter, longer = sorted((words(expected), words(found)), key=len)
    return bool(shorter) and set(shorter) <= set(longer)


def check_answer_key(session: Session, path: Path, *, use_vpic: bool = True) -> dict:
    """Run the decoder over VINs whose right answers are known (columns vin, make, country and
    optionally year, model, market). Layer 1 is done when no correct VIN is rejected and make and
    country match; layer 2 when 95% of US-market VINs get the right model from vPIC."""
    from app.vin_cars import identify

    report = {"vins": 0, "rejected": [], "make_wrong": [], "country_wrong": [], "year_wrong": [],
              "model_wrong": [], "model_unknown": [], "us_market": 0, "us_right_from_vpic": 0}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if not (row.get("vin") or "").strip():
                continue
            report["vins"] += 1
            result = decode(session, row["vin"], save=False)
            if not result.valid:
                report["rejected"].append((row["vin"], result.problem))
                continue
            if row.get("make") and not (_same(row["make"], result.make) or _same(row["make"], result.manufacturer)):
                report["make_wrong"].append((row["vin"], row["make"], result.make or result.manufacturer))
            if row.get("country") and row["country"].strip().upper() != (result.country or ""):
                report["country_wrong"].append((row["vin"], row["country"], result.country))
            if row.get("year") and result.year_trusted and str(result.model_year) != row["year"].strip():
                report["year_wrong"].append((row["vin"], row["year"], result.model_year))
            if not row.get("model"):
                continue
            car = identify(session, result, use_vpic=use_vpic)
            right = car.found and _same_model(row["model"], car.model)
            if not car.found:
                report["model_unknown"].append((row["vin"], row["model"]))
            elif not right:
                report["model_wrong"].append((row["vin"], row["model"], car.model, car.source))
            # "US" in the market column; without one, cars built in North America.
            market = (row.get("market") or "").strip().upper()
            if market == "US" or (not market and result.country in {"US", "CA", "MX"}):
                report["us_market"] += 1
                report["us_right_from_vpic"] += bool(right and car.source == "VPIC")
    return report


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.vin")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("load-wmi", help="reload maker codes from app/data/")
    vpic = commands.add_parser("refresh-vpic", help="download vPIC's maker codes into app/data/")
    vpic.add_argument("--cache", type=Path, default=Path(".vpic-cache"))
    key = commands.add_parser("check", help="measure the decoder against an answer key CSV")
    key.add_argument("csv", type=Path)
    key.add_argument("--no-vpic", action="store_true", help="don't ask vPIC (offline)")
    args = parser.parse_args(argv)
    if args.command == "refresh-vpic":
        print(f"{refresh_vpic(args.cache)} vPIC maker codes written to app/data/wmi_vpic.csv")
        return

    from app.database import SessionLocal

    with SessionLocal() as session:
        if args.command == "load-wmi":
            print(f"{load_wmi(session)} maker codes loaded")
            return
        report = check_answer_key(session, args.csv, use_vpic=not args.no_vpic)
    total = report["vins"] or 1
    print(f"VINs: {report['vins']}")
    if report["us_market"]:
        share = 100 * report["us_right_from_vpic"] / report["us_market"]
        print(f"US-market VINs with the right model from vPIC: {report['us_right_from_vpic']} of {report['us_market']} ({share:.1f}%; goal 95%)")
    for name in ("rejected", "make_wrong", "country_wrong", "year_wrong", "model_wrong", "model_unknown"):
        rows = report[name]
        print(f"{name}: {len(rows)} ({100 * len(rows) / total:.1f}%)")
        for row in rows[:20]:
            print("   ", *row)
    sys.exit(1 if report["rejected"] else 0)


if __name__ == "__main__":
    main()
