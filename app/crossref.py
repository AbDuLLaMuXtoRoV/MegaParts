"""Cross-reference: layer 5 of the VIN decoder plan (docs/vin-decoder.md).

Leads from a part number (a carmaker's OE number from a customer, a catalogue or, later, a VIN
lookup) to the parts our sellers stock, which often carry another number: a newer OE number or
an aftermarket brand's own. In the plan's order, at most two links deep, because longer chains
drift to parts that don't fit:

1. exact: parts carrying the number itself;
2. replacements: newer OE numbers, followed old → new only (REPLACEMENT links, supersessions);
3. equivalents: other numbers for the same part (EQUIVALENT links): cross lists staff upload or
   type in, and seller pairs staff confirmed (the cross_refs table).

Two numbers a seller lists on one part are only a suggestion until staff confirm them: in our
price lists they are often a left and a right part (tie rod ends 94583708/09) or intake and
exhaust valves, which must never be offered for each other.

Brand and number go together: a number with a brand matches only that brand's parts; a carmaker
number without a brand matches any. Each match is labelled for customers: ORIGINAL, NEWER
(original, newer number) or EQUIVALENT (another brand's part). Staff reject wrong links and
spot-check matches; a match marked wrong is not shown again for that number.
"""

from __future__ import annotations

import csv
import io
import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from openpyxl import load_workbook
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.auth import COOKIE_NAME, session_user
from app.config import get_settings
from app.database import get_session
from app.models import (
    Brand,
    CrossRef,
    FitReport,
    MatchCheck,
    Product,
    ReferenceNumber,
    Supersession,
    SupplierOffer,
)
from app.normalization import normalize_code
from app.offers import active_sorted_offers

MAX_LINKS = 2
# A seller's own code is not a part number: it links nothing.
SKIPPED_TYPES = ("SUPPLIER_SKU",)
ORIGINAL_ORIGINS = {"ORIGINAL", "GENUINE"}
KIND_ORDER = {"ORIGINAL": 0, "NEWER": 1, "EQUIVALENT": 2}
SPOT_CHECK_GOAL = 200

# (normalized number, brand key); an empty brand key matches any brand.
Node = tuple[str, str]


def brand_key(name: str | None) -> str:
    """"Mercedes-Benz" and "MERCEDES BENZ" are one brand."""
    return normalize_code(name or "")


def _agree(one: str, other: str) -> bool:
    return not one or not other or one == other


def _brand_keys(session: Session) -> dict[int, str]:
    return {brand_id: brand_key(name) for brand_id, name in session.execute(select(Brand.id, Brand.name))}


def _ref_brand(ref_type: str | None, number_brand_id: int | None, product_brand_id: int | None,
               keys: dict[int, str]) -> str:
    """The brand a part's number belongs to: the one recorded with it, the part's own brand for
    an aftermarket article, none for a carmaker number."""
    if number_brand_id:
        return keys.get(number_brand_id, "")
    if ref_type == "AFTERMARKET" and product_brand_id:
        return keys.get(product_brand_id, "")
    return ""


@dataclass(frozen=True)
class Step:
    """One link followed: NEWER (a replacement) or EQUIVALENT, from one number to another."""

    kind: str
    from_node: Node
    to_node: Node
    number: str
    source: str
    link_id: int | None = None
    # The seller's part that lists both numbers, for seller links.
    product_id: str | None = None


@dataclass(frozen=True)
class Reach:
    start: str
    number: str
    steps: tuple[Step, ...] = ()


@dataclass(frozen=True)
class Match:
    product_id: str
    kind: str
    # The part's own number that matched, and the number asked about.
    number: str
    start: str
    steps: tuple[Step, ...]

    @property
    def links(self) -> int:
        return len(self.steps)

    @property
    def path(self) -> list[str]:
        return [self.start, *(step.number for step in self.steps)]


def _pair(one: Node, other: Node) -> tuple[Node, Node]:
    return (one, other) if one <= other else (other, one)


def _rejected_pairs(session: Session, norms: set[str]) -> set[tuple[Node, Node]]:
    rows = session.execute(
        select(CrossRef.norm_a, CrossRef.brand_a_key, CrossRef.norm_b, CrossRef.brand_b_key)
        .where(CrossRef.status == "REJECTED", or_(CrossRef.norm_a.in_(norms), CrossRef.norm_b.in_(norms)))
    ).all()
    return {_pair((a, ka), (b, kb)) for a, ka, b, kb in rows}


def _part_numbers(session: Session, product_ids, keys: dict[int, str]) -> dict[str, list[tuple[Node, str]]]:
    """Each part's numbers: (node, number as written)."""
    rows = session.execute(
        select(ReferenceNumber.product_id, ReferenceNumber.normalized_number, ReferenceNumber.number,
               ReferenceNumber.type, ReferenceNumber.number_brand_id, Product.brand_id)
        .join(Product, Product.id == ReferenceNumber.product_id)
        .where(ReferenceNumber.product_id.in_(product_ids), ReferenceNumber.type.not_in(SKIPPED_TYPES),
               Product.is_searchable.is_(True))
    ).all()
    numbers: dict[str, list[tuple[Node, str]]] = defaultdict(list)
    for product_id, norm, number, ref_type, number_brand_id, brand_id in rows:
        if norm:
            numbers[product_id].append(((norm, _ref_brand(ref_type, number_brand_id, brand_id, keys)), number))
    return numbers


def _carrying(norms: set[str]):
    return (
        select(ReferenceNumber.product_id)
        .where(ReferenceNumber.normalized_number.in_(norms), ReferenceNumber.type.not_in(SKIPPED_TYPES))
    )


def _matching(frontier: dict[Node, Reach], norm: str, key: str) -> list[tuple[Node, Reach]]:
    return [(node, path) for node, path in frontier.items() if node[0] == norm and _agree(node[1], key)]


class _Follower:
    """Adds one step to a path, unless the number was reached already or the pair is rejected."""

    def __init__(self, reached: dict[Node, Reach], found: dict[Node, Reach], rejected: set) -> None:
        self.reached, self.found, self.rejected = reached, found, rejected

    def __call__(self, from_node: Node, path: Reach, to_node: Node, number: str, kind: str, source: str,
                 link_id: int | None = None, product_id: str | None = None) -> None:
        if to_node in self.reached or to_node in self.found or _pair(from_node, to_node) in self.rejected:
            return
        step = Step(kind, from_node, to_node, number, source, link_id, product_id)
        self.found[to_node] = Reach(path.start, number, (*path.steps, step))


def _reach(session: Session, start: dict[Node, str], keys: dict[int, str], max_links: int) -> dict[Node, Reach]:
    """Every number reachable from the start in at most `max_links` links, by its shortest path."""
    reached = {node: Reach(number, number) for node, number in start.items()}
    frontier = dict(reached)
    for _ in range(max_links):
        if not frontier:
            break
        norms = {norm for norm, _ in frontier}
        rejected = _rejected_pairs(session, norms)
        found: dict[Node, Reach] = {}
        follow = _Follower(reached, found, rejected)
        matching = lambda norm, key, frontier=frontier: _matching(frontier, norm, key)

        # Links from the table (staff, uploaded cross lists, later 17vin).
        links = session.scalars(
            select(CrossRef).where(CrossRef.status != "REJECTED",
                                   or_(CrossRef.norm_a.in_(norms), CrossRef.norm_b.in_(norms)))
            .order_by(CrossRef.id)
        ).all()
        for link in links:
            kind = "NEWER" if link.link_type == "REPLACEMENT" else "EQUIVALENT"
            ends = [((link.norm_a, link.brand_a_key), (link.norm_b, link.brand_b_key), link.number_b)]
            if link.link_type != "REPLACEMENT":  # a replacement never leads back to the older number
                ends.append(((link.norm_b, link.brand_b_key), (link.norm_a, link.brand_a_key), link.number_a))
            for (norm, key), to_node, number in ends:
                for from_node, path in matching(norm, key):
                    follow(from_node, path, to_node, number, kind, link.source, link_id=link.id)

        # Supersessions: an old number replaced by a newer part's numbers.
        superseded = [
            (row, normalize_code(row.old_number_raw))
            for row in session.scalars(select(Supersession))
            if normalize_code(row.old_number_raw) in norms
        ]
        if superseded:
            newer = _part_numbers(session, {row.new_product_id for row, _ in superseded}, keys)
            for row, norm in superseded:
                for from_node, path in matching(norm, keys.get(row.old_brand_id, "") if row.old_brand_id else ""):
                    for to_node, number in newer.get(row.new_product_id, []):
                        follow(from_node, path, to_node, number, "NEWER", "SUPERSESSION", product_id=row.new_product_id)

        reached.update(found)
        frontier = found
    return reached


def find_matches(session: Session, start: dict[Node, str], *, exclude: set[str] | frozenset = frozenset(),
                 max_links: int = MAX_LINKS) -> list[Match]:
    """Parts our sellers stock for these numbers, closest first: exact, then fewer links."""
    start = {node: number for node, number in start.items() if node[0]}
    if not start:
        return []
    keys = _brand_keys(session)
    reached = _reach(session, start, keys, max_links)
    start_norms = {norm for norm, _ in start}
    wrong = set(session.execute(
        select(MatchCheck.product_id).where(MatchCheck.verdict == "WRONG", MatchCheck.norm.in_(start_norms))
    ).scalars())
    rows = session.execute(
        select(ReferenceNumber.product_id, ReferenceNumber.normalized_number, ReferenceNumber.number,
               ReferenceNumber.type, ReferenceNumber.number_brand_id, Product.brand_id, Product.origin)
        .join(Product, Product.id == ReferenceNumber.product_id)
        .where(Product.is_searchable.is_(True), ReferenceNumber.type.not_in(SKIPPED_TYPES),
               ReferenceNumber.normalized_number.in_({norm for norm, _ in reached}))
    ).all()
    paths_by_norm: dict[str, list[tuple[str, Reach]]] = defaultdict(list)
    for (norm, key), path in reached.items():
        paths_by_norm[norm].append((key, path))
    best: dict[str, Match] = {}
    for product_id, norm, number, ref_type, number_brand_id, brand_id, origin in rows:
        if product_id in exclude or product_id in wrong:
            continue
        brand = _ref_brand(ref_type, number_brand_id, brand_id, keys)
        original = (origin or "").upper() in ORIGINAL_ORIGINS
        for key, path in paths_by_norm[norm]:
            if not _agree(key, brand):
                continue
            newer = bool(path.steps) and all(step.kind == "NEWER" for step in path.steps)
            kind = ("NEWER" if newer else "ORIGINAL") if original else "EQUIVALENT"
            match = Match(product_id, kind, number, path.start, path.steps)
            current = best.get(product_id)
            if current is None or (match.links, KIND_ORDER[match.kind]) < (current.links, KIND_ORDER[current.kind]):
                best[product_id] = match
    return sorted(best.values(), key=lambda match: (match.links, KIND_ORDER[match.kind], match.product_id))


def numbers_of(session: Session, product: Product) -> dict[Node, str]:
    """A part's own numbers, as a starting point (the part page's "same part, other brands")."""
    return dict(_part_numbers(session, [product.id], _brand_keys(session)).get(product.id, []))


def linked_matches(session: Session, number: str) -> dict[str, Match]:
    """Parts a typed number reaches only through links (exact hits are found by search itself)."""
    norm = normalize_code(number)
    if not norm:
        return {}
    return {match.product_id: match for match in find_matches(session, {(norm, ""): number.strip()}) if match.links}


# ---------- Links staff add ----------


def save_link(session: Session, *, number_a: str, number_b: str, brand_a: str | None = None,
              brand_b: str | None = None, link_type: str = "EQUIVALENT", source: str = "MANUAL",
              status: str = "ACTIVE", note: str | None = None, supplier_id: int | None = None) -> tuple[CrossRef, bool]:
    """Adds a link (or takes a staff decision on one); returns it and whether it is new."""
    a = (brand_a or None, number_a.strip(), normalize_code(number_a), brand_key(brand_a))
    b = (brand_b or None, number_b.strip(), normalize_code(number_b), brand_key(brand_b))
    if not a[2] or not b[2]:
        raise ValueError("Both numbers are needed")
    if (a[2], a[3]) == (b[2], b[3]):
        raise ValueError("The two numbers are the same")
    if link_type == "EQUIVALENT" and (b[2], b[3]) < (a[2], a[3]):
        a, b = b, a
    link = session.scalar(select(CrossRef).where(
        CrossRef.norm_a == a[2], CrossRef.brand_a_key == a[3], CrossRef.norm_b == b[2],
        CrossRef.brand_b_key == b[3], CrossRef.link_type == link_type,
    ))
    if link is not None:
        if status != "ACTIVE":
            link.status, link.reviewed_at = status, datetime.now(UTC)
        return link, False
    link = CrossRef(
        brand_a=a[0], number_a=a[1], norm_a=a[2], brand_a_key=a[3], brand_b=b[0], number_b=b[1],
        norm_b=b[2], brand_b_key=b[3], link_type=link_type, source=source, status=status, note=note,
        supplier_id=supplier_id, reviewed_at=datetime.now(UTC) if status != "ACTIVE" else None,
    )
    session.add(link)
    session.flush()
    return link, True


_HEADERS = {
    "number_a": ("number a", "number_a", "number 1", "oem", "oe number", "номер a", "номер 1", "оригинал"),
    "number_b": ("number b", "number_b", "number 2", "analog", "cross", "номер b", "номер 2", "аналог"),
    "brand_a": ("brand a", "brand_a", "brand 1", "бренд a", "бренд 1"),
    "brand_b": ("brand b", "brand_b", "brand 2", "бренд b", "бренд 2"),
    "type": ("type", "link", "тип"),
}


def _rows(content: bytes, filename: str) -> list[list]:
    if filename.lower().endswith(".csv"):
        text = content.decode("utf-8-sig", errors="replace")
        dialect = csv.Sniffer().sniff(text[:2000], delimiters=",;\t") if text.strip() else csv.excel
        return [list(row) for row in csv.reader(io.StringIO(text), dialect)]
    try:
        sheet = load_workbook(io.BytesIO(content), read_only=True, data_only=True).worksheets[0]
    except Exception as error:  # openpyxl raises many kinds for a file that is not xlsx
        raise ValueError("The file is not an Excel (.xlsx) workbook or a .csv file") from error
    return [list(row) for row in sheet.iter_rows(values_only=True)]


def import_cross_list(session: Session, content: bytes, filename: str, staff: str) -> dict:
    """A cross list from a seller or a catalogue: one link per row."""
    rows = _rows(content, filename)
    columns: dict[str, int] = {}
    header_index = 0
    for header_index, row in enumerate(rows[:5]):
        headers = [" ".join(str(value or "").lower().split()) for value in row]
        columns = {name: next((i for i, value in enumerate(headers) if value in names), -1)
                   for name, names in _HEADERS.items()}
        if columns["number_a"] >= 0 and columns["number_b"] >= 0:
            break
    else:
        raise ValueError('The file needs a "Number A" and a "Number B" column (brands and type are optional)')
    cell = lambda row, name: str(row[columns[name]] or "").strip() if 0 <= columns[name] < len(row) else ""
    result = {"rows": 0, "added": 0, "already_there": 0, "invalid": []}
    note = f"Cross list {filename} uploaded by {staff}"[:300]
    for line, row in enumerate(rows[header_index + 1:], start=header_index + 2):
        if not cell(row, "number_a") and not cell(row, "number_b"):
            continue
        result["rows"] += 1
        replacement = any(word in cell(row, "type").lower() for word in ("replace", "supersed", "замен", "new"))
        try:
            _, added = save_link(
                session, number_a=cell(row, "number_a"), number_b=cell(row, "number_b"),
                brand_a=cell(row, "brand_a") or None, brand_b=cell(row, "brand_b") or None,
                link_type="REPLACEMENT" if replacement else "EQUIVALENT", source="FILE", note=note,
            )
        except ValueError as error:
            result["invalid"].append(f"Row {line}: {error}")
            continue
        result["added" if added else "already_there"] += 1
    session.commit()
    return result


# ---------- Admin API ----------

router = APIRouter(prefix="/api/admin/crossref", tags=["Cross-reference"])
SessionDep = Annotated[Session, Depends(get_session)]


def _staff(request: Request) -> str:
    return session_user(get_settings(), request.cookies.get(COOKIE_NAME)) or "staff"


def _products(session: Session, product_ids) -> dict[str, Product]:
    return {product.id: product for product in session.scalars(
        select(Product).where(Product.id.in_(product_ids)).options(
            selectinload(Product.brand), selectinload(Product.supplier_offers).selectinload(SupplierOffer.supplier),
        )
    )}


def _part_out(product: Product | None) -> dict | None:
    if product is None:
        return None
    return {"id": product.id, "name": product.name, "brand": product.brand.name if product.brand else None,
            "origin": product.origin, "side": product.side, "position": product.position,
            "offers": len(active_sorted_offers(product.supplier_offers))}


def _consecutive(one: str, other: str) -> bool:
    """96284384 and 96284385: usually a left and a right part, or two parts of one set."""
    return one.isdigit() and other.isdigit() and len(one) == len(other) and abs(int(one) - int(other)) <= 2


def seller_pairs(session: Session) -> list[dict]:
    """Numbers sellers list together on one part that staff have not decided on yet: confirmed,
    they become links; consecutive numbers (left and right?) come last."""
    keys = _brand_keys(session)
    several = (
        select(ReferenceNumber.product_id).where(ReferenceNumber.type.not_in(SKIPPED_TYPES))
        .group_by(ReferenceNumber.product_id)
        .having(func.count(func.distinct(ReferenceNumber.normalized_number)) > 1)
    )
    pairs: dict[tuple[Node, Node], dict] = {}
    for product_id, numbers in _part_numbers(session, several, keys).items():
        written = dict(numbers)
        nodes = sorted(written)
        for index, one in enumerate(nodes):
            for other in nodes[index + 1:]:
                if one[0] != other[0]:
                    pair = pairs.setdefault((one, other), {"nodes": (one, other), "numbers": (written[one], written[other]), "together": []})
                    pair["together"].append(product_id)
    decided = {_pair((a, ka), (b, kb)) for a, ka, b, kb in session.execute(
        select(CrossRef.norm_a, CrossRef.brand_a_key, CrossRef.norm_b, CrossRef.brand_b_key))}
    open_pairs = [pair for key, pair in pairs.items() if key not in decided]
    carriers: dict[str, set[str]] = defaultdict(set)
    norms = {node[0] for pair in open_pairs for node in pair["nodes"]}
    for product_id, numbers in _part_numbers(session, _carrying(norms), keys).items():
        for (norm, _key), _number in numbers:
            carriers[norm].add(product_id)
    products = _products(session, {pid for ids in carriers.values() for pid in ids})
    out = []
    for pair in open_pairs:
        (a, b), (number_a, number_b) = pair["nodes"], pair["numbers"]
        together = set(pair["together"])
        out.append({
            "number_a": number_a, "brand_a": a[1] or None, "number_b": number_b, "brand_b": b[1] or None,
            "consecutive": _consecutive(a[0], b[0]),
            "together": [_part_out(products.get(pid)) for pid in sorted(together) if pid in products],
            "only_a": [_part_out(products.get(pid)) for pid in sorted(carriers[a[0]] - together) if pid in products],
            "only_b": [_part_out(products.get(pid)) for pid in sorted(carriers[b[0]] - together) if pid in products],
        })
    out.sort(key=lambda pair: (pair["consecutive"], -len(pair["together"]), pair["number_a"]))
    return out


def _match_out(match: Match, products: dict[str, Product], checks: dict[str, str]) -> dict:
    return {
        "part": _part_out(products.get(match.product_id)), "kind": match.kind, "number": match.number,
        "start": match.start, "links": match.links, "path": match.path, "check": checks.get(match.product_id),
        "steps": [
            {"kind": step.kind, "number": step.number, "source": step.source, "link_id": step.link_id,
             "via_part": _part_out(products.get(step.product_id)) if step.product_id else None,
             "from": list(step.from_node), "to": list(step.to_node)}
            for step in match.steps
        ],
    }


def _lookup(session: Session, number: str, brand: str | None = None) -> dict:
    norm = normalize_code(number)
    matches = find_matches(session, {(norm, brand_key(brand)): number.strip()}) if norm else []
    ids = {match.product_id for match in matches} | {
        step.product_id for match in matches for step in match.steps if step.product_id
    }
    checks = dict(session.execute(
        select(MatchCheck.product_id, MatchCheck.verdict).where(MatchCheck.norm == norm)
    ).all())
    wrong = [pid for pid, verdict in checks.items() if verdict == "WRONG"]
    products = _products(session, ids | set(wrong))
    return {
        "number": number.strip(), "matches": [_match_out(match, products, checks) for match in matches],
        "marked_wrong": [_part_out(products.get(pid)) for pid in wrong if pid in products],
    }


@router.get("/summary")
def summary(session: SessionDep) -> dict:
    links: dict[str, dict[str, int]] = defaultdict(dict)
    for source, status, count in session.execute(
        select(CrossRef.source, CrossRef.status, func.count()).group_by(CrossRef.source, CrossRef.status)
    ):
        links[source][status] = count
    checks = dict(session.execute(select(MatchCheck.verdict, func.count()).group_by(MatchCheck.verdict)).all())
    shared = session.scalar(select(func.count()).select_from(
        select(ReferenceNumber.normalized_number)
        .where(ReferenceNumber.type.not_in(SKIPPED_TYPES))
        .group_by(ReferenceNumber.normalized_number)
        .having(func.count(func.distinct(ReferenceNumber.product_id)) > 1).subquery()
    ))
    return {
        "links": links, "shared_numbers": shared or 0,
        "checks": {"ok": checks.get("OK", 0), "wrong": checks.get("WRONG", 0), "goal": SPOT_CHECK_GOAL},
        "reported": session.scalar(select(func.count(func.distinct(FitReport.product_id))).where(FitReport.fits.is_(False))) or 0,
    }


@router.get("/lookup")
def lookup(session: SessionDep, number: Annotated[str, Query(min_length=1, max_length=200)],
           brand: Annotated[str | None, Query(max_length=120)] = None) -> dict:
    """What a customer would be shown for this number, with how each part was reached."""
    return _lookup(session, number, brand)


@router.get("/suggestions")
def suggestions(session: SessionDep, limit: Annotated[int, Query(ge=1, le=200)] = 30) -> dict:
    """Seller pairs waiting for a decision: the same part, or two different parts?"""
    pairs = seller_pairs(session)
    return {"total": len(pairs), "pairs": pairs[:limit]}


@router.get("/sample")
def sample(session: SessionDep, size: Annotated[int, Query(ge=1, le=20)] = 5) -> list[dict]:
    """Random matches nobody has checked yet: an OE number from a seller's part, and a part it
    leads to through another number or brand."""
    checked = set(session.execute(select(MatchCheck.norm, MatchCheck.product_id)).all())
    numbers = session.execute(
        select(ReferenceNumber.normalized_number, func.min(ReferenceNumber.number))
        .where(ReferenceNumber.type.in_(("OE", "OES")))
        .group_by(ReferenceNumber.normalized_number)
        .having(func.count(func.distinct(ReferenceNumber.product_id)) > 1)
    ).all()
    random.shuffle(numbers)
    picked: list[dict] = []
    for norm, number in numbers[:size * 10]:
        matches = [match for match in find_matches(session, {(norm, ""): number})
                   if (norm, match.product_id) not in checked and match.kind != "ORIGINAL"]
        if matches:
            pick = random.choice(matches).product_id
            found = _lookup(session, number)
            found["matches"] = [match for match in found["matches"] if match["part"] and match["part"]["id"] == pick]
            picked.append(found)
        if len(picked) == size:
            break
    return picked


class CheckIn(BaseModel):
    number: str = Field(min_length=1, max_length=200)
    product_id: str = Field(max_length=64)
    verdict: Literal["OK", "WRONG"]
    kind: str | None = Field(default=None, max_length=20)
    links: int = Field(default=0, ge=0, le=MAX_LINKS)


@router.post("/checks")
def check_match(payload: CheckIn, request: Request, session: SessionDep) -> dict:
    """Staff's verdict on one match. WRONG hides the part for this number from now on."""
    if session.get(Product, payload.product_id) is None:
        raise HTTPException(status_code=404, detail="Unknown part")
    norm = normalize_code(payload.number)
    check = session.scalar(select(MatchCheck).where(MatchCheck.norm == norm, MatchCheck.product_id == payload.product_id))
    if check is None:
        check = MatchCheck(norm=norm, product_id=payload.product_id)
        session.add(check)
    check.number, check.verdict, check.kind, check.links = payload.number.strip(), payload.verdict, payload.kind, payload.links
    check.checked_by, check.created_at = _staff(request), datetime.now(UTC)
    session.commit()
    return {"verdict": check.verdict}


@router.delete("/checks")
def undo_check(session: SessionDep, number: Annotated[str, Query(min_length=1)],
               product_id: Annotated[str, Query()]) -> dict:
    check = session.scalar(select(MatchCheck).where(MatchCheck.norm == normalize_code(number), MatchCheck.product_id == product_id))
    if check is not None:
        session.delete(check)
        session.commit()
    return {"removed": check is not None}


class LinkIn(BaseModel):
    number_a: str = Field(min_length=1, max_length=200)
    number_b: str = Field(min_length=1, max_length=200)
    brand_a: str | None = Field(default=None, max_length=120)
    brand_b: str | None = Field(default=None, max_length=120)
    link_type: Literal["EQUIVALENT", "REPLACEMENT"] = "EQUIVALENT"
    # VERIFIED adds a link staff checked; REJECTED stops one being followed or suggested again.
    status: Literal["VERIFIED", "REJECTED"] = "VERIFIED"
    # SELLER: a decision on two numbers a seller listed together; MANUAL: staff typed it in.
    source: Literal["MANUAL", "SELLER"] = "MANUAL"
    note: str | None = Field(default=None, max_length=300)


def _link_out(link: CrossRef) -> dict:
    return {name: getattr(link, name) for name in (
        "id", "brand_a", "number_a", "brand_b", "number_b", "link_type", "source", "status", "note",
        "created_at", "reviewed_at",
    )}


@router.post("/links")
def add_link(payload: LinkIn, request: Request, session: SessionDep) -> dict:
    try:
        link, added = save_link(
            session, number_a=payload.number_a, number_b=payload.number_b, brand_a=payload.brand_a,
            brand_b=payload.brand_b, link_type=payload.link_type, source=payload.source, status=payload.status,
            note=payload.note or f"Added by {_staff(request)}",
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    session.commit()
    return _link_out(link) | {"added": added}


class LinkUpdate(BaseModel):
    status: Literal["ACTIVE", "VERIFIED", "REJECTED"]


@router.patch("/links/{link_id}")
def update_link(link_id: int, payload: LinkUpdate, session: SessionDep) -> dict:
    link = session.get(CrossRef, link_id)
    if link is None:
        raise HTTPException(status_code=404, detail="Unknown link")
    link.status, link.reviewed_at = payload.status, datetime.now(UTC)
    session.commit()
    return _link_out(link)


@router.get("/links")
def list_links(session: SessionDep, status: str | None = None, q: str | None = None,
               limit: Annotated[int, Query(ge=1, le=200)] = 50) -> list[dict]:
    query = select(CrossRef).order_by(CrossRef.id.desc()).limit(limit)
    if status:
        query = query.where(CrossRef.status == status)
    if q and (norm := normalize_code(q)):
        query = query.where(or_(CrossRef.norm_a.contains(norm), CrossRef.norm_b.contains(norm)))
    return [_link_out(link) for link in session.scalars(query)]


@router.post("/upload")
async def upload(request: Request, session: SessionDep, file: Annotated[UploadFile, File()]) -> dict:
    try:
        return import_cross_list(session, await file.read(), file.filename or "", _staff(request))
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/reported")
def reported(session: SessionDep) -> list[dict]:
    """Parts buyers said don't fit their car: check the numbers and links that led to them."""
    rows = session.execute(
        select(FitReport.product_id, func.count(FitReport.id), func.max(FitReport.created_at))
        .where(FitReport.fits.is_(False)).group_by(FitReport.product_id)
        .order_by(func.count(FitReport.id).desc()).limit(50)
    ).all()
    products = _products(session, [row[0] for row in rows])
    numbers = _part_numbers(session, [row[0] for row in rows], _brand_keys(session))
    labels = defaultdict(list)
    for product_id, label in session.execute(
        select(FitReport.product_id, FitReport.vehicle_label).where(FitReport.fits.is_(False)).distinct()
    ):
        if label:
            labels[product_id].append(label)
    return [
        {"part": _part_out(products.get(product_id)), "reports": count, "last": last,
         "numbers": [number for _, number in numbers.get(product_id, [])], "cars": labels[product_id][:5]}
        for product_id, count, last in rows if product_id in products
    ]
