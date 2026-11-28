"""OEM check: a parts catalogue file checks the OEM codes sellers give.

The file (collected from AUTODOC) lists other makers' parts (BOSCH, TRW, ...) with the
carmaker OE codes each one replaces and the cars it fits. It is loaded into two tables. When a
part with an OE code arrives in a seller's price list (app.price_list_import), the seller's
part type is compared with the file's part types for that code:

- CONFIRMED: the file lists the code for the same kind of part. The code is marked checked,
  and the part gets the cars and the analog numbers (other brands' articles) the file gives.
- WRONG: the file lists the code only for other kinds of part (the seller says expansion tank,
  the file says wheel brake cylinder). A new part is held as DRAFT, hidden from buyers until
  staff approve it in the catalog editor; a part already on the site gets a review note.
- UNKNOWN: the code is not in the file, or a part type could not be read: nothing changes.

AUTODOC states its catalogue data comes from TecAlliance, so the file itself stays out of the
repository. Load it (this replaces the previous file and checks the parts already listed):
    python -m app.oem_reference load path/to/catalogue.xlsx
Check the catalogue again, or only report what would change:
    python -m app.oem_reference check [--dry-run]
"""

from __future__ import annotations

import argparse
import math
import re
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import delete, exists, func, insert, select
from sqlalchemy.orm import Session, selectinload

from app.catalog import refresh_products
from app.models import (
    Brand,
    CatalogReviewItem,
    Fitment,
    OemReferenceCode,
    OemReferencePart,
    Product,
    ReferenceNumber,
    Vehicle,
)
from app.normalization import normalize_code, normalize_text
from app.oem import valid_oem

VERIFIED_BY = "AUTODOC"
FILE_SOURCE = "TECDOC"  # the catalog's list value for TecAlliance data (AUTODOC's source)
OE_TYPES = ("OE", "OES")

# The file's part types, read into our categories. First match wins. None: kits, sets of two
# parts and fitting parts, which are not the part itself and are never compared.
_TYPE_RULES: tuple[tuple[str, str | None], ...] = (
    ((r"discs? and pads|and timing belt|fitting kit|accessory kit|repair kit|repair set|"
      r"mounting kit|guide sleeve|holding bracket|breather screw|caliper piston|dust cover|"
      r"protective cap|bump stop|rubber buffer|link set|clock spring|^windscreen$|window glass|"
      r"wear (sensor|indicator)|gasket set, brake caliper|oil filter housing cap|"
      r"^(engine )?oil cooler$"),
     None),
    # A gasket or seal named after the part it seals ("Gasket, water pump") is a gasket.
    ((r"(gasket|seal(ing)? ring|^seal),? .*(water pump|fuel pump|vacuum pump|oil filter|"
      r"chain tensioner|head cover bolt)|oil filter housing gasket"), "CAT-ENG-GSK"),
    # Brakes
    (r"brake pad", "CAT-BRK-PAD"),
    (r"brake shoe|handbrake shoe", "CAT-BRK-SHOE"),
    (r"brake disc(?!.*(screw|bolt))", "CAT-BRK-DISC"),
    (r"brake drum", "CAT-BRK-DRUM"),
    (r"wheel (brake )?cylinder", "CAT-BRK-WCYL"),
    (r"brake master cylinder", "CAT-BRK-MCYL"),
    (r"brake (booster|servo|vacuum)|vacuum pump, brake|check valve, brake", "CAT-BRK-VAC"),
    (r"brake (force|pressure) regulator", "CAT-BRK-REG"),
    (r"abs sensor|wheel speed sensor|abs ring|sensor ring, abs", "CAT-BRK-ABS"),
    (r"handbrake cable|parking brake cable|cable, parking brake", "CAT-BRK-CABLE"),
    (r"brake (hose|line|pipe)", "CAT-BRK-HOSE"),
    (r"bolt|screw|\bnuts?\b|\bstuds?\b|sump plug$|drain plug|clip", "CAT-ACC-FAST"),
    (r"caliper", "CAT-BRK-CAL"),
    # Filters
    (r"pollen filter|cabin filter|interior air filter", "CAT-FLT-CAB"),
    (r"oil filter", "CAT-FLT-OIL"),
    (r"fuel filter", "CAT-FLT-FUEL"),
    (r"air filter", "CAT-FLT-AIR"),
    # Suspension and steering
    (r"strut (mount|bearing|support)|mounting, shock absorber", "CAT-SUS-MOUNT"),
    (r"bush, shock absorber", "CAT-SUS-BUSH"),
    (r"shock absorber|suspension strut$", "CAT-SUS-SHOCK"),
    (r"leaf spring", "CAT-SUS-LEAF"),
    (r"coil spring|suspension spring", "CAT-SUS-SPRING"),
    (r"anti-? ?roll bar link|stabili[sz]er (bar )?link|coupling rod", "CAT-SUS-LINK"),
    (r"bush|silent ?block|mounting, (control|trailing|suspension|axle)|sleeve, control arm",
     "CAT-SUS-BUSH"),
    (r"ball joint", "CAT-SUS-BALL"),
    (r"suspension arm|control arm|trailing arm|wishbone|track control|strut, wheel suspension",
     "CAT-SUS-ARM"),
    (r"wheel (bearing|hub)", "CAT-SUS-HUB"),
    (r"steering knuckle|stub axle", "CAT-SUS-KNUCK"),
    (r"(track|tie) rod end", "CAT-STR-TIE"),
    (r"tie rod|track rod|axial joint", "CAT-STR-ROD"),
    (r"steering (rack |gear )?(boot|gaiter)|bellow, steering|boot, steering", "CAT-STR-BOOT"),
    (r"^steering (rack|gear)", "CAT-STR-RACK"),
    (r"steering pump|hydraulic pump, steering", "CAT-STR-PUMP"),
    (r"power steering fluid|hydraulic (oil|fluid)", "CAT-OIL-PS"),
    (r"steering column switch|combination switch|ignition (switch|lock)|control stalk", "CAT-EL-SW"),
    # Driveline
    (r"cv (joint )?boot|(bellow|boot), drive ?shaft|drive ?shaft boot", "CAT-DRV-BOOT"),
    ((r"shaft seal, (manual|automatic) transmission|drive ?shaft seal|seal, drive ?shaft|"
      r"shaft seal, (differential|transfer)"), "CAT-DRV-SEAL"),
    (r"cv joint|joint (kit)?, drive ?shaft", "CAT-DRV-CV"),
    (r"drive ?shaft", "CAT-DRV-SHAFT"),
    (r"release bearing|concentric slave", "CAT-DRV-CLBRG"),  # a slave cylinder with the bearing
    (r"clutch (master |slave )?cylinder|slave cylinder", "CAT-DRV-CLCYL"),
    (r"clutch cable", "CAT-DRV-CLCAB"),
    (r"clutch (kit|plate|disc|pressure plate)", "CAT-DRV-CLKIT"),
    (r"(gearbox|transmission) mount|mounting, (manual|automatic) transmission", "CAT-DRV-GBMNT"),
    (r"engine mount", "CAT-ENG-MOUNT"),
    (r"transmission (fluid|oil)|gear(box)? oil|axle oil", "CAT-OIL-GEAR"),
    # Engine
    (r"timing belt kit|^timing belt$", "CAT-ENG-TBELT"),
    (r"chain tensioner", "CAT-ENG-TTEN"),
    (r"timing chain", "CAT-ENG-TCHAIN"),
    (r"tensioner|deflection|guide pulley|idler pulley", "CAT-ENG-TTEN"),
    (r"alternator|generator", "CAT-EL-ALT"),
    (r"serpentine belt|v-?ribbed belt|v-belt|^drive belt$|fan belt", "CAT-ENG-DBELT"),
    (r"water pump", "CAT-COOL-PUMP"),
    (r"crankshaft seal|shaft seal, crankshaft", "CAT-ENG-CRANK"),
    (r"camshaft seal|shaft seal, camshaft", "CAT-ENG-CAM"),
    (r"valve stem seal", "CAT-ENG-VSEAL"),
    (r"head gasket", "CAT-ENG-HGSK"),
    (r"(rocker|valve|cylinder head) cover gasket|gasket, cylinder head cover", "CAT-ENG-VCGSK"),
    ((r"exhaust (pipe |manifold )?gasket|gasket, exhaust|exhaust (clamp|hanger)|"
      r"(holder|clamp( set)?), exhaust"), "CAT-EXH-GSK"),
    (r"door seal|window seal|weatherstrip|seal, (door|window|bonnet|tailgate)", "CAT-BODY-SEAL"),
    (r"windscreen washer|washer (fluid )?pump|wiper (motor|linkage|arm)", "CAT-BODY-WMECH"),
    (r"washer fluid|screenwash", "CAT-OIL-WASH"),
    # "Seal, oil pump" is the file's name for the oil pump's gasket.
    (r"gasket|seal(ing)? ring|o-ring|washer|^seal,", "CAT-ENG-GSK"),
    (r"^seal\b|shaft seal|oil seal", "CAT-ENG-SEALS"),
    (r"oil pump", "CAT-ENG-OPUMP"),
    (r"(camshaft|crankshaft)( position)? sensor|crankshaft pulse|rpm sensor", "CAT-EL-SENS"),
    (r"camshaft", "CAT-ENG-CAMSH"),
    (r"crankshaft bearing|big end bearing|main bearing|con-?rod bearing", "CAT-ENG-BRG"),
    (r"crankshaft|connecting rod", "CAT-ENG-CRSH"),
    (r"piston", "CAT-ENG-PIST"),
    (r"cylinder (liner|sleeve)", "CAT-ENG-LINER"),
    (r"^cylinder head$", "CAT-ENG-HEAD"),
    (r"(inlet|intake|exhaust) valve|valve lifter|tappet|rocker arm|cam follower", "CAT-ENG-VALVE"),
    (r"filler cap", "CAT-ENG-CAP"),
    ((r"egr|exhaust gas recirculation|pcv|crankcase breather|^rocker cover$|^valve cover$|"
      r"^oil sump$|turbocharger|^(intake|inlet) manifold$"), "CAT-ENG-OTHER"),
    # Ignition and electrics
    (r"spark plug", "CAT-IGN-PLUG"),
    (r"ignition coil|coil unit", "CAT-IGN-COIL"),
    (r"ignition (lead|cable|wire)", "CAT-IGN-WIRE"),
    (r"ignition (module|control)|control unit, ignition", "CAT-IGN-MOD"),
    (r"coil boot|plug, (spark plug|ignition coil)|connector, ignition coil", "CAT-IGN-BOOT"),
    (r"battery", "CAT-EL-BATT"),
    (r"starter", "CAT-EL-START"),
    (r"bulb", "CAT-EL-BULB"),
    (r"fuse|relay", "CAT-EL-RELAY"),
    (r"lambda sensor|oxygen sensor|nox sensor", "CAT-EXH-O2"),
    (r"sensor|switch|sender unit", "CAT-EL-SENS"),
    (r"wiring|cable set|harness|connector", "CAT-EL-WIRE"),
    (r"instrument cluster|speedometer", "CAT-EL-DASH"),
    # Cooling and heating
    (r"thermostat", "CAT-COOL-THERM"),
    (r"expansion tank|coolant tank|radiator cap", "CAT-COOL-TANK"),
    (r"fan, (radiator|engine cooling)|radiator fan|fan (clutch|motor)|cooling fan", "CAT-COOL-FAN"),
    (r"heater core|heat exchanger, interior", "CAT-COOL-HEAT"),
    (r"(radiator|coolant|heater) (hose|pipe)", "CAT-COOL-HOSE"),
    (r"radiator", "CAT-COOL-RAD"),
    (r"air conditioning compressor|compressor, air conditioning|a/?c compressor", "CAT-COOL-AC"),
    (r"compressor|drier|dryer|condenser|evaporator|air conditioning|expansion valve",
     "CAT-COOL-ACP"),
    (r"blower|heater|heating", "CAT-COOL-HTR"),
    (r"antifreeze|coolant", "CAT-OIL-COOL"),
    # Fuel and exhaust
    (r"fuel pump|petrol pump|fuel feed unit|fuel (supply |sender )?module", "CAT-FUEL-PUMP"),
    (r"injector|injection (valve|nozzle)", "CAT-FUEL-INJ"),
    (r"throttle body", "CAT-FUEL-THR"),
    (r"idle (air )?control|idle speed", "CAT-FUEL-IAC"),
    (r"pressure regulator", "CAT-FUEL-REG"),
    (r"accelerator (cable|pedal)|throttle cable", "CAT-FUEL-GAS"),
    (r"carburet", "CAT-FUEL-CARB"),
    (r"catalytic converter", "CAT-EXH-CAT"),
    (r"silencer|muffler", "CAT-EXH-MUF"),
    (r"exhaust pipe|front pipe|resonator|(flexible|corrugated) pipe", "CAT-EXH-PIPE"),
    # Body and lights
    (r"headlight|headlamp", "CAT-BODY-HEAD"),
    (r"tail ?light|rear ?light|rear lamp", "CAT-BODY-TAIL"),
    (r"\blights?\b|\blamps?\b|indicator|reflector", "CAT-BODY-LAMP"),  # not "clamp"
    (r"mirror", "CAT-BODY-MIRROR"),
    (r"window (regulator|lifter)", "CAT-BODY-WIN"),
    (r"wiper blade", "CAT-BODY-WIPER"),
    (r"strut|gas spring|lock|door handle|bonnet cable|release cable|hinge", "CAT-BODY-OTHER"),
    # Oils
    (r"engine oil|motor oil", "CAT-OIL-ENG"),
    (r"brake fluid", "CAT-OIL-BRK"),
)
_COMPILED_TYPES = tuple((re.compile(pattern, re.IGNORECASE), category) for pattern, category in _TYPE_RULES)
# Kits of several parts list their parts' codes too (a clutch kit lists its release bearing's):
# a code found only on kits can confirm a kit but never makes another part wrong.
_KIT = re.compile(r"\bkit\b|gasket set", re.IGNORECASE)

# A general category the name reader gives sellers' wording, and the specific ones it covers.
_GENERAL = {
    "CAT-EL-SENS": {"CAT-EXH-O2", "CAT-BRK-ABS", "CAT-EL-SW"},
    "CAT-DRV-BRG": {"CAT-SUS-HUB", "CAT-DRV-CLBRG", "CAT-SUS-MOUNT"},
    "CAT-ENG-SEALS": {"CAT-ENG-CRANK", "CAT-ENG-CAM", "CAT-DRV-SEAL", "CAT-ENG-VSEAL"},
    "CAT-ENG-GSK": {"CAT-ENG-HGSK", "CAT-ENG-VCGSK", "CAT-EXH-GSK"},
    "CAT-BODY-LAMP": {"CAT-BODY-HEAD", "CAT-BODY-TAIL"},
}
# Parts sellers call by one another's names.
_SAME_PART = (
    {"CAT-BRK-PAD", "CAT-BRK-SHOE"},
    {"CAT-STR-ROD", "CAT-STR-TIE"},
    {"CAT-COOL-RAD", "CAT-COOL-FAN"},
    {"CAT-COOL-FAN", "CAT-COOL-ACP"},  # an A/C condenser fan is a radiator fan
    {"CAT-ENG-GSK", "CAT-ENG-SEALS"},
    {"CAT-COOL-AC", "CAT-COOL-ACP"},
    {"CAT-COOL-HEAT", "CAT-COOL-HTR"},
    {"CAT-FUEL-PUMP", "CAT-FUEL-MOD", "CAT-FUEL-STR"},
    {"CAT-IGN-COIL", "CAT-IGN-MOD"},
    {"CAT-DRV-CV", "CAT-DRV-SHAFT"},
    {"CAT-EXH-MUF", "CAT-EXH-PIPE", "CAT-EXH-CAT"},
    {"CAT-ENG-MOUNT", "CAT-DRV-GBMNT"},
)

# The file's engine versions (as written in its model columns) that are our cars, as
# (column, version, (make, model, part of our generation)). Bodies and engines not sold here
# (estates, diesels, gas versions, the M400 Spark) are left out: their parts may not fit ours.
ENGINE_CARS: tuple[tuple[str, str, tuple[str, str, str]], ...] = (
    ("Chevrolet Cobalt", r"^II 1\.5 Petrol .*\bL2C\b", ("Chevrolet", "Cobalt", "1.5")),
    ("Ravon R4 (Cobalt)", r"\b1\.5 Petrol .*\bL2C\b", ("Chevrolet", "Cobalt", "1.5")),
    ("Chevrolet Lacetti", r"^Saloon \(J200\) 1\.6 Petrol .*\bLXT\b", ("Chevrolet", "Lacetti", "1.6")),
    ("Chevrolet Lacetti", r"^Saloon \(J200\) 1\.8 Petrol .*\bLDA\b", ("Chevrolet", "Lacetti", "1.8")),
    ("Daewoo Gentra", r"\b1\.5 Petrol .*\bB ?15 ?D2\b", ("Chevrolet", "Gentra", "1.5")),
    ("Ravon Gentra", r"\b1\.5 Petrol .*\bB ?15 ?D2\b", ("Chevrolet", "Gentra", "1.5")),
    ("Daewoo Nexia", r"^I Saloon \(N100\) 1\.5 Petrol .*\bG15MF\b", ("Daewoo", "Nexia", "N100 · 1.5 SOHC")),
    ("Daewoo Nexia", r"^I Saloon \(N100\) 1\.5 16V Petrol .*\bA15MF\b",
     ("Daewoo", "Nexia", "N100 · 1.5 DOHC")),
    ("Daewoo Nexia", r"^II Saloon \(N150\) 1\.5 Petrol", ("Daewoo", "Nexia", "N150 · 1.5")),
    ("Daewoo Nexia", r"^II Saloon \(N150\) 1\.6 Petrol", ("Daewoo", "Nexia", "N150 · 1.6")),
    ("Ravon Nexia R3", r"\b1\.5 Petrol .*\bB15D2\b", ("Chevrolet", "Nexia 3", "1.5")),
    ("Chevrolet Aveo", r"^/ Kalos Saloon \(T250, T255\) 1\.5 Petrol", ("Chevrolet", "Aveo", "T250")),
    ("Chevrolet Spark", r"^\(M300\) 1\.0 Petrol .*\b(B10D1|LMT)\b", ("Chevrolet", "Spark", "M300 · 1.0")),
    ("Chevrolet Spark", r"^\(M300\) 1\.2 Petrol .*\bB12D1\b", ("Chevrolet", "Spark", "M300 · 1.25")),
    ("Ravon R2 (Spark)", r"\b1\.2 Petrol", ("Chevrolet", "Spark", "M300 · 1.25")),
    ("Daewoo Matiz", r"^I Hatchback \(M100, M150\) 0\.8 Petrol .*\bF8CV\b", ("Daewoo", "Matiz", "0.8")),
    ("Ravon Matiz", r"\b0\.8 Petrol .*\bF8CV\b", ("Daewoo", "Matiz", "0.8")),
    ("Chevrolet Captiva", r"^\(C100, C140\) 2\.4 (4WD )?Petrol .*\bLD9", ("Chevrolet", "Captiva", "C100 · 2.4")),
    ("Chevrolet Captiva", r"^\(C100, C140\) 3\.2 4WD Petrol .*\bLU1\b", ("Chevrolet", "Captiva", "C100 · 3.2")),
    ("Chevrolet Captiva", r"^\(C100, C140\) 2\.4 (4WD )?Petrol .*\b(LE5|A 24 XE)\b",
     ("Chevrolet", "Captiva", "C140 · 2.4")),
    ("Chevrolet Captiva", r"^\(C100, C140\) 3\.0 4WD Petrol .*\bLFW\b", ("Chevrolet", "Captiva", "C140 · 3.0")),
    ("Chevrolet Malibu", r"^VIII \(V300\) 2\.4 Petrol .*\bLE9", ("Chevrolet", "Malibu", "VIII (V300) · 2.4")),
    ("Chevrolet Malibu", r"^IX 1\.5 T Petrol .*\bLFV\b", ("Chevrolet", "Malibu", "IX (E2XX) · 1.5T")),
    ("Chevrolet Malibu", r"^IX 2\.0 Petrol .*\bLTG\b", ("Chevrolet", "Malibu", "IX (E2XX) · 2.0T")),
)
_COMPILED_CARS = tuple((column, re.compile(pattern), "|".join(car)) for column, pattern, car in ENGINE_CARS)
# A car is added when this share of the file's matching parts lists it, and at least two do:
# one maker's part often replaces several OE codes and fits every car of each. A part alone
# counts only when it replaces few codes.
CAR_SHARE = 0.5
CAR_MAX_CODES = 3


@lru_cache(maxsize=4096)
def category_of(part_type: str | None) -> str | None:
    """Our category for one of the file's part types, None when it is not compared."""
    for pattern, category in _COMPILED_TYPES:
        if pattern.search(part_type or ""):
            return category
    return None


def _group(category_id: str) -> str:
    return "-".join(category_id.split("-")[:2])


def compatible(ours: str, theirs: str) -> bool:
    """Whether a part we call `ours` can carry a code the file lists for `theirs`."""
    if ours == theirs:
        return True
    if ours == _group(theirs) or theirs == _group(ours):
        return True  # a group heading ("Filters") covers its part types
    if _group(ours) == _group(theirs) and (ours.endswith("-OTHER") or theirs.endswith("-OTHER")):
        return True
    if theirs in _GENERAL.get(ours, ()) or ours in _GENERAL.get(theirs, ()):
        return True
    return any(ours in same and theirs in same for same in _SAME_PART)


# Reading and loading the file

@dataclass
class FilePart:
    id: str
    part_type: str
    brand: str
    article: str
    codes: dict[str, str]  # normalized -> as listed
    cars: list[str]


def _header_index(header: list[str]) -> dict[str, int]:
    index = {name: position for position, name in enumerate(header) if name}
    oe_column = next(
        (name for name in header
         if name and "OE codes" in name and not name.startswith(("#", "Other"))),
        None,
    )
    missing = [name for name in ("Part ID", "Part type", "Brand", "Article no.") if name not in index]
    if missing or oe_column is None:
        raise ValueError(
            "Not a parts catalogue: the Parts sheet needs the columns Part ID, Part type, Brand, "
            "Article no. and an OE codes column"
        )
    index["OE"] = index[oe_column]
    other = next((name for name in header if name and name.startswith("Other") and "OE codes" in name), None)
    if other is not None:
        index["OTHER"] = index[other]
    return index


_OUR_MAKES = re.compile(r"\b(CHEVROLET|DAEWOO|RAVON)\b")
_NOTE = re.compile(r"\d+\s*X|X\s*\d+|-", re.IGNORECASE)


def _cell_codes(text: str) -> list[str]:
    """The codes in one listed entry, without what collecting left around them: a maker
    ("SGM) (95025848", "CHEVROLET (SGMW) (96273708") or a count ("96 273 708 (10x)",
    "94535242(x10)")."""
    return [segment.strip() for segment in re.split(r"[()]", text)
            if valid_oem(segment) and not _NOTE.fullmatch(segment.strip())]


def _file_codes(oe_cell: str, other_cell: str) -> dict[str, str]:
    """normalized -> as listed. The OE column, and the Chevrolet/Daewoo codes the collector
    put among other makes when autodoc's maker label had a stray bracket ("BUICK SGM),
    CHEVROLET, DAEWOO (96561754")."""
    listed = [code for entry in oe_cell.split(",") for code in _cell_codes(entry)]
    for entry in other_cell.split(";"):
        makers, bracket, code = entry.rpartition("(")
        if bracket and _OUR_MAKES.search(makers.upper()):
            listed.extend(_cell_codes(code))
    codes: dict[str, str] = {}
    for code in listed:
        codes.setdefault(normalize_code(code), code[:60])
    return codes


def _cars(row: tuple, index: dict[str, int]) -> list[str]:
    cars = []
    for column, pattern, car in _COMPILED_CARS:
        position = index.get(column)
        cell = row[position] if position is not None and position < len(row) else None
        if cell and car not in cars and any(pattern.search(label.strip()) for label in str(cell).split("|")):
            cars.append(car)
    return cars


def read_catalogue(path: Path) -> list[FilePart]:
    """The file's parts that list at least one carmaker code, with our cars they fit."""
    book = load_workbook(path, read_only=True, data_only=True)
    if "Parts" not in book.sheetnames:
        raise ValueError("Not a parts catalogue: there is no sheet called Parts")
    rows = book["Parts"].iter_rows(values_only=True)
    index = _header_index([str(name).strip() if name is not None else "" for name in next(rows)])
    parts: dict[str, FilePart] = {}
    for row in rows:
        def cell(name: str, row=row) -> str:
            position = index.get(name)
            value = row[position] if position is not None and position < len(row) else None
            return "" if value is None else str(value).strip()

        codes = _file_codes(cell("OE"), cell("OTHER"))
        part_id = cell("Part ID")
        if not codes or not part_id or part_id in parts:
            continue
        parts[part_id] = FilePart(
            id=part_id[:64], part_type=cell("Part type")[:200], brand=cell("Brand")[:120],
            article=cell("Article no.")[:120], codes=codes, cars=_cars(row, index),
        )
    book.close()
    return list(parts.values())


def load_catalogue(session: Session, path: Path) -> dict:
    """Replace the stored file with this one."""
    parts = read_catalogue(path)
    session.execute(delete(OemReferenceCode))
    session.execute(delete(OemReferencePart))
    source = path.name[:300]
    for start in range(0, len(parts), 2000):
        chunk = parts[start:start + 2000]
        session.execute(insert(OemReferencePart), [
            {"id": part.id, "part_type": part.part_type, "brand": part.brand,
             "article": part.article, "cars": part.cars, "source": source}
            for part in chunk
        ])
        session.execute(insert(OemReferenceCode), [
            {"normalized_code": normalized, "part_id": part.id, "code": code}
            for part in chunk for normalized, code in part.codes.items()
        ])
    session.flush()
    return {
        "parts": len(parts),
        "codes": len({code for part in parts for code in part.codes}),
        "parts_with_our_cars": sum(1 for part in parts if part.cars),
        "parts_compared": sum(1 for part in parts if category_of(part.part_type)),
    }


# The check

@dataclass
class RefPart:
    id: str
    part_type: str
    category_id: str | None
    brand: str
    article: str
    cars: tuple[str, ...]
    codes: int = 0  # how many OE codes the file lists for it

    @property
    def kit(self) -> bool:
        return bool(_KIT.search(self.part_type))


@dataclass
class Verdict:
    status: str = "UNKNOWN"  # CONFIRMED, WRONG or UNKNOWN
    confirmed: list[str] = field(default_factory=list)  # normalized codes the file confirms
    wrong: list[tuple[str, list[str]]] = field(default_factory=list)  # (code, the file's types)
    analogs: list[tuple[str, str]] = field(default_factory=list)  # (brand, article)
    vehicle_ids: list[str] = field(default_factory=list)


class OemReference:
    """The stored file, kept in memory for one price list or one catalogue check."""

    def __init__(self, session: Session):
        self.session = session
        self.codes: dict[str, list[RefPart]] = defaultdict(list)
        parts: dict[str, RefPart] = {}
        rows = session.execute(
            select(OemReferenceCode.normalized_code, OemReferencePart.id, OemReferencePart.part_type,
                   OemReferencePart.brand, OemReferencePart.article, OemReferencePart.cars)
            .join(OemReferencePart, OemReferenceCode.part_id == OemReferencePart.id)
        ).all()
        for code, part_id, part_type, brand, article, cars in rows:
            part = parts.get(part_id)
            if part is None:
                part = parts[part_id] = RefPart(part_id, part_type, category_of(part_type), brand,
                                                article, tuple(cars or ()))
            part.codes += 1
            self.codes[code].append(part)
        self._vehicles: dict[str, list[str]] | None = None

    def vehicles(self, car: str) -> list[str]:
        """Our vehicle ids for a "make|model|generation part" key."""
        if self._vehicles is None:
            self._vehicles = defaultdict(list)
            keys = {car for parts in self.codes.values() for part in parts for car in part.cars}
            for vehicle in self.session.scalars(select(Vehicle)):
                for key in keys:
                    make, model, generation = key.split("|")
                    if (vehicle.make, vehicle.model) == (make, model) and generation in (vehicle.generation or ""):
                        self._vehicles[key].append(vehicle.id)
        return self._vehicles.get(car, [])

    def check(self, numbers: list[str], category_id: str | None) -> Verdict:
        verdict = Verdict()
        if not self.codes or category_id is None:
            return verdict
        matching: dict[str, RefPart] = {}
        for number in numbers:
            normalized = normalize_code(number)
            compared = [part for part in self.codes.get(normalized, []) if part.category_id]
            if not compared or normalized in verdict.confirmed:
                continue
            same = [part for part in compared if compatible(category_id, part.category_id)]
            if same:
                verdict.confirmed.append(normalized)
                matching.update((part.id, part) for part in same)
            elif not all(part.kit for part in compared):
                verdict.wrong.append((number, sorted({part.part_type for part in compared
                                                      if not part.kit})))
        if verdict.wrong:
            verdict.status = "WRONG"
        elif verdict.confirmed:
            verdict.status = "CONFIRMED"
            parts = sorted(matching.values(), key=lambda part: part.id)
            seen = set()
            for part in parts:
                key = (normalize_text(part.brand), normalize_code(part.article))
                if part.brand and key[1] and key not in seen:
                    seen.add(key)
                    verdict.analogs.append((part.brand, part.article))
            verdict.vehicle_ids = list(dict.fromkeys(
                vehicle_id for car in agreed_cars(parts) for vehicle_id in self.vehicles(car)
            ))
        return verdict


def agreed_cars(parts: list[RefPart]) -> list[str]:
    """The car keys enough of the file's parts list (see CAR_SHARE), most listed first."""
    with_cars = [part for part in parts if part.cars]
    if len(with_cars) == 1 and with_cars[0].codes > CAR_MAX_CODES:
        with_cars = []
    votes = Counter(car for part in with_cars for car in part.cars)
    needed = max(min(2, len(with_cars)), math.ceil(CAR_SHARE * len(with_cars)))
    return [car for car, count in votes.most_common() if count >= needed]


@dataclass
class KnownPart:
    """What the file says a code is: for a buyer who typed a code no part on the site has."""
    code: str  # letters and digits only (the file spells one code several ways: "9-60536-21")
    category_id: str | None  # our part type; None when the file names only kits or sets
    part_types: list[str]  # the file's own names, most listed first
    cars: list[str]  # "Daewoo Matiz 0.8"


def known_part(session: Session, number: str) -> KnownPart | None:
    code = normalize_code(number)
    if not code:
        return None
    rows = session.scalars(
        select(OemReferencePart)
        .join(OemReferenceCode, OemReferenceCode.part_id == OemReferencePart.id)
        .where(OemReferenceCode.normalized_code == code)
    ).all()
    if not rows:
        return None
    counts = dict(session.execute(
        select(OemReferenceCode.part_id, func.count())
        .where(OemReferenceCode.part_id.in_([part.id for part in rows]))
        .group_by(OemReferenceCode.part_id)
    ).all())
    parts = [RefPart(part.id, part.part_type, category_of(part.part_type), part.brand, part.article,
                     tuple(part.cars or ()), counts.get(part.id, 1)) for part in rows]
    # The part itself, not the kits and sets that contain it; the commonest type if they differ.
    categories = Counter(part.category_id for part in parts if part.category_id and not part.kit)
    category_id = categories.most_common(1)[0][0] if categories else None
    if category_id:
        parts = [part for part in parts if part.category_id
                 and not part.kit and compatible(category_id, part.category_id)]
    types = Counter(part.part_type for part in parts if part.part_type)
    return KnownPart(
        code=code,
        category_id=category_id,
        part_types=[name for name, _ in types.most_common(3)],
        cars=[" ".join(car.split("|")) for car in agreed_cars(parts)],
    )


def apply_confirmed(product: Product, verdict: Verdict, brand_for: Callable[[str], Brand],
                    now: datetime | None = None) -> bool:
    """Mark the confirmed codes checked; add the file's analog numbers and cars."""
    now = now or datetime.now(UTC)
    changed = False
    for reference in product.reference_numbers:
        if (reference.type in OE_TYPES and reference.normalized_number in verdict.confirmed
                and not reference.verified):
            reference.verified = True
            reference.verified_by = VERIFIED_BY
            reference.verified_at = now
            reference.confidence = "HIGH"
            changed = True
    have = {(reference.normalized_number, reference.type) for reference in product.reference_numbers}
    for brand_name, article in verdict.analogs:
        normalized = normalize_code(article)
        if (normalized, "AFTERMARKET") in have:
            continue
        product.reference_numbers.append(ReferenceNumber(
            number=article, normalized_number=normalized, type="AFTERMARKET",
            number_brand=brand_for(brand_name), cross_source=FILE_SOURCE, confidence="HIGH",
        ))
        have.add((normalized, "AFTERMARKET"))
        changed = True
    attributes = {attribute.attribute_code: attribute.value for attribute in product.attributes}
    fitted = {fitment.vehicle_id for fitment in product.fitments}
    for vehicle_id in verdict.vehicle_ids:
        if vehicle_id not in fitted:
            product.fitments.append(Fitment(
                vehicle_id=vehicle_id, fitment_source=FILE_SOURCE, confidence="HIGH",
                position=attributes.get("position"), side=attributes.get("side"),
            ))
            fitted.add(vehicle_id)
            changed = True
    return changed


def flag_wrong(session: Session, product: Product, verdict: Verdict, *, held: bool,
               supplier: str | None = None, raw_name: str | None = None) -> int:
    """A review note per wrong code, shown on the part in the catalog editor. A note staff
    already resolved is not opened again."""
    session.flush()  # the note points at the part, which must be saved first
    ours = product.category.name_uz if product.category else product.category_id
    added = 0
    for number, types in verdict.wrong:
        raw_id = f"OEM-{product.id}-{normalize_code(number)}"[:64]
        if session.get(CatalogReviewItem, raw_id) is not None:
            continue
        reason = (f"OEM {number}: katalog faylida bu raqam «{', '.join(types)}» uchun, "
                  f"bu detal esa «{ours}» — raqamni tekshiring")
        if held:
            reason += ". Tasdiqlanmaguncha xaridorlarga ko'rinmaydi (holati DRAFT)"
        session.add(CatalogReviewItem(
            raw_id=raw_id, supplier=supplier, product_id=product.id, raw_name=raw_name,
            parsed_product_name=product.name, brand=product.brand.name if product.brand else None,
            reference=number, review_reason=reason, status="TO REVIEW",
        ))
        added += 1
    return added


class BrandCache:
    """Brands by name, created for analog makers the catalog does not list yet."""

    def __init__(self, session: Session):
        self.session = session
        self.brands = {brand.normalized_name: brand for brand in session.scalars(select(Brand))}

    def __call__(self, name: str) -> Brand:
        key = normalize_text(name)
        if key not in self.brands:
            brand = Brand(name=name, normalized_name=key, brand_type="AFTERMARKET",
                          quality_tier="UNKNOWN")
            self.session.add(brand)
            self.session.flush()
            self.brands[key] = brand
        return self.brands[key]


def check_catalogue(session: Session) -> dict:
    """Run the check over every catalogue part with an OE code. Parts already on the site
    are not hidden: a wrong code gets a review note."""
    reference = OemReference(session)
    brand_for = BrandCache(session)
    products = session.scalars(
        select(Product)
        .where(exists().where(ReferenceNumber.product_id == Product.id,
                              ReferenceNumber.type.in_(OE_TYPES)))
        .options(selectinload(Product.reference_numbers), selectinload(Product.fitments),
                 selectinload(Product.attributes), selectinload(Product.brand),
                 selectinload(Product.category))
        .order_by(Product.id)
    ).all()
    counts = Counter()
    changed = []
    now = datetime.now(UTC)
    for product in products:
        numbers = [reference.number for reference in product.reference_numbers
                   if reference.type in OE_TYPES]
        verdict = reference.check(numbers, product.category_id)
        counts[verdict.status] += 1
        if verdict.status == "CONFIRMED" and apply_confirmed(product, verdict, brand_for, now):
            changed.append(product.id)
        elif verdict.status == "WRONG":
            counts["notes"] += flag_wrong(session, product, verdict, held=False)
    session.flush()
    refresh_products(session, changed)
    return {"parts_checked": len(products), "confirmed": counts["CONFIRMED"],
            "wrong": counts["WRONG"], "not_in_file": counts["UNKNOWN"],
            "parts_updated": len(changed), "review_notes": counts["notes"]}


def main() -> None:
    from app.database import SessionLocal

    parser = argparse.ArgumentParser(description="Check sellers' OEM codes against a parts catalogue file.")
    commands = parser.add_subparsers(dest="command", required=True)
    load = commands.add_parser("load", help="Replace the stored file and check the catalogue")
    load.add_argument("file", type=Path)
    check = commands.add_parser("check", help="Check the catalogue's OEM codes again")
    check.add_argument("--dry-run", action="store_true", help="Report only, change nothing")
    args = parser.parse_args()
    with SessionLocal() as session:
        if args.command == "load":
            print("file:", load_catalogue(session, args.file))
        print("catalogue:", check_catalogue(session))
        if getattr(args, "dry_run", False):
            session.rollback()
            print("dry run: nothing saved")
        else:
            session.commit()


if __name__ == "__main__":
    main()
