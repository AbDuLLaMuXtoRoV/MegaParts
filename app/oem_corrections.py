"""OEM corrections file: sellers' rows with each row's OEM code checked on autodoc.parts.

The file ("Ehtiyot_qismlar_OEM_tuzatilgan_v3.xlsx", sheet "All parts") names the seller's
file and row, the code the seller wrote ("Brand OEM code (as in file)"), the code the check
found ("Correct OEM code") and how it was found ("autodoc.parts check"). Each row is matched
to our part through the seller's row (RawSupplierProduct.source_row), and the part name must
agree. Then, by how the code was found:

- Matches, Partly on autodoc, Fixed: the code is added to the part if it is missing. It is
  marked checked only when we can confirm it ourselves: the parts catalogue file
  (app.oem_reference) lists it for the same kind of part, or autodoc's part type in this
  file agrees with ours. When either says another kind of part, the part gets a review
  note instead, and a code it does not have is not added.
- Fixed, Wrong - not fixed: the seller's code is wrong. A typo of the right code (a lost
  leading 0, one digit missing or extra) stays on the part as the seller's code: buyers who
  copy the seller's label still find it, but it is not shown as the OEM code. A code that
  belongs to another part is removed. Both leave a review note.
- Not on autodoc: the seller's code is added if missing, not marked checked.
- Found by article number: the code autodoc lists for the seller's article is added, unless
  a check says it is another kind of part.
- Found by model: a guess (one of the codes for that kind of part on that car). It goes to
  Admin -> OEM codes as a suggestion, shown to buyers only once staff accept it.
- Check: the codes stay as they are, with the file's doubt as a review note.

A part whose rows give unrelated codes (different cars' parts merged into one) gets no new
codes, only a note. Running the same file again changes nothing more.

    python -m app.oem_corrections path/to/file.xlsx [--dry-run]
"""

from __future__ import annotations

import argparse
import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalog import product_loading_options, refresh_product
from app.models import (
    CatalogReviewItem,
    OemSuggestion,
    Product,
    RawSupplierProduct,
    ReferenceNumber,
    Supplier,
)
from app.normalization import normalize_code, normalize_text
from app.oem import valid_oem
from app.oem_reference import VERIFIED_BY, OemReference, category_of, compatible
from app.price_list_import import reference_type

SHEET = "All parts"
COLUMNS = {
    "source": "Source file",
    "row": "Row in source",
    "name": "Part name (as in file)",
    "seller": "Brand OEM code (as in file)",
    "correct": "Correct OEM code",
    "autodoc": "What the brand code is on autodoc.parts",
    "status": "autodoc.parts check",
    "note": "What was wrong / note",
}
OE_TYPES = ("OE", "OES")
CONFIRMED = ("Matches", "Partly on autodoc")
FIXED, WRONG, NOT_ON_AUTODOC = "Fixed", "Wrong – not fixed", "Not on autodoc"
BY_ARTICLE, CHECK = "Found by article number", "Check"
GUESSED = ("Found by model (low confidence)", "Found by model (high confidence)")
# Rows whose codes go on the part; their code sets must agree for a part made of many rows.
ADDING = (*CONFIRMED, FIXED, NOT_ON_AUTODOC, BY_ARTICLE, CHECK)
# Autodoc found nothing for the seller's code: a typo, not another part's code.
_NOT_FOUND = ("no exact match", "not found on autodoc", "not listed on autodoc")
# The seller's label sometimes adds a side or colour to a code we already have (85710A80D00-L).
_SUFFIX = 3
# Too many rows that do not match their seller's row: the lists were uploaded again since.
MAX_UNMATCHED_SHARE = 0.05
_TOKEN = re.compile(r"[A-Z0-9]+(?:-[A-Z0-9]+)*")


@dataclass
class Row:
    source: str
    row: int
    name: str
    seller: list[str]
    correct: list[str]
    autodoc: str
    status: str
    note: str
    supplier: Supplier | None = None


@dataclass
class Report:
    rows: int = 0
    rows_matched: int = 0
    not_matched: list[str] = field(default_factory=list)
    codes_added: int = 0
    codes_checked: int = 0
    seller_codes_removed: list[str] = field(default_factory=list)
    seller_codes_kept: list[str] = field(default_factory=list)  # typos, now the seller's code
    suggestions: int = 0
    notes: int = 0
    not_added: int = 0  # a check says another kind of part
    merged_parts: list[str] = field(default_factory=list)
    parts_changed: int = 0


def codes(value: object) -> list[str]:
    """The codes in a cell: "96935785 / 96935787", "P96813425" (sellers' GM prefix)."""
    found = []
    for piece in str(value or "").upper().split("/"):
        for token in _TOKEN.findall(piece):
            if re.fullmatch(r"P\d[A-Z0-9-]*", token):
                token = token[1:]
            if valid_oem(token) and token not in found:
                found.append(token)
    return found


def _near(a: str, b: str) -> bool:
    """One character apart: a lost leading 0, a missing, extra or mistyped digit."""
    a, b = normalize_code(a), normalize_code(b)
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b, strict=True)) <= 1
    short, long = sorted((a, b), key=len)
    return any(long[:i] + long[i + 1:] == short for i in range(len(long)))


def read_rows(path: Path) -> list[Row]:
    book = load_workbook(path, read_only=True, data_only=True)
    if SHEET not in book.sheetnames:
        raise ValueError(f"Not an OEM corrections file: there is no sheet called {SHEET}")
    rows = book[SHEET].iter_rows(values_only=True)
    header = [str(name).strip() if name is not None else "" for name in next(rows)]
    missing = [title for title in COLUMNS.values() if title not in header]
    if missing:
        raise ValueError(f"Not an OEM corrections file: missing columns {', '.join(missing)}")
    index = {key: header.index(title) for key, title in COLUMNS.items()}
    found = []
    for values in rows:
        def cell(key: str, values=values) -> str:
            position = index[key]
            value = values[position] if position < len(values) else None
            return "" if value is None else str(value).strip()

        if not cell("source") or not cell("name") or not cell("row").isdigit():
            continue
        found.append(Row(
            source=cell("source"), row=int(cell("row")), name=cell("name"),
            seller=codes(cell("seller")), correct=codes(cell("correct")),
            autodoc=cell("autodoc"), status=cell("status"), note=cell("note"),
        ))
    book.close()
    return found


def _supplier_for(source: str, suppliers: list[Supplier]) -> Supplier:
    """"BOS-KOS SECO UZ" is the seller BOS-KOS: the longest seller name the file name starts with."""
    key = normalize_text(source)
    matches = [supplier for supplier in suppliers
               if key == normalize_text(supplier.name) or key.startswith(normalize_text(supplier.name) + " ")]
    if not matches:
        raise ValueError(f"No seller matches the file's source {source!r}")
    best = max(len(normalize_text(supplier.name)) for supplier in matches)
    matches = [supplier for supplier in matches if len(normalize_text(supplier.name)) == best]
    if len(matches) > 1:
        raise ValueError(f"More than one seller matches {source!r}")
    return matches[0]


def _same_name(a: str, b: str) -> bool:
    a, b = normalize_text(a), normalize_text(b)
    return bool(a and b) and (a == b or a in b or b in a)


def _file_types(text: str) -> list[str]:
    """Autodoc's part types for a code, from "Shock absorber; Technology Shock absorber"."""
    types = []
    for part in text.split(";"):
        part = re.sub(r"\(.*?\)", "", part).split(" – ")[0].strip()
        if part:
            types.append(part)
    return types


class _Importer:
    def __init__(self, session: Session, path: Path, report: Report):
        self.session, self.report = session, report
        self.tag = path.name
        self.now = datetime.now(UTC)
        self.reference = OemReference(session)
        self.changed: set[str] = set()

    # Our own checks of a code

    def _types_agree(self, product: Product, text: str) -> bool | None:
        """Whether autodoc's part type in the file is ours; None when it cannot be read."""
        categories = [category for category in map(category_of, _file_types(text)) if category]
        if not categories or not product.category_id:
            return None
        return any(compatible(product.category_id, category) for category in categories)

    def _verdict(self, product: Product, code: str, file_types: str | None,
                 types_prove: bool = True) -> str:
        """CONFIRMED (one of our checks agrees, none disagrees), WRONG or UNKNOWN.

        Autodoc's part type in the file proves a code when it is the type of the code's own
        listings; for a code found through an article it can only disprove it."""
        status = self.reference.check([code], product.category_id).status
        agree = self._types_agree(product, file_types) if file_types is not None else None
        if status == "WRONG" or agree is False:
            return "WRONG"
        return "CONFIRMED" if status == "CONFIRMED" or (agree and types_prove) else "UNKNOWN"

    # Changes to a part

    def _ref(self, product: Product, code: str) -> ReferenceNumber | None:
        normalized = normalize_code(code)
        return next((ref for ref in product.reference_numbers if ref.normalized_number == normalized
                     and ref.type in OE_TYPES), None) or next(
            (ref for ref in product.reference_numbers if ref.normalized_number == normalized), None)

    def _has_longer_form(self, product: Product, code: str) -> bool:
        normalized = normalize_code(code)
        return any(normalized.startswith(ref.normalized_number)
                   and 0 < len(normalized) - len(ref.normalized_number) <= _SUFFIX
                   for ref in product.reference_numbers if ref.type in OE_TYPES)

    def _add(self, product: Product, row: Row, code: str, *, source: str, checked: bool,
             like: ReferenceNumber | None = None, sellers_own: bool = False) -> None:
        reference = self._ref(product, code)
        if reference is None:
            if sellers_own and self._has_longer_form(product, code):
                return  # the seller's side or colour mark on a code the part has
            # The file gives carmaker codes, and sometimes a maker's article (Bosch 0580453434):
            # told apart by shape, as the price-list import does.
            kind = "AFTERMARKET" if reference_type(code) == "AFTERMARKET" else "OE"
            reference = ReferenceNumber(
                number=code, normalized_number=normalize_code(code), type=kind,
                number_brand_id=like.number_brand_id if like is not None and kind != "OE" else None,
                source_supplier_id=row.supplier.id, cross_source=source, confidence="MEDIUM",
                notes=f"{self.tag}: {row.source} row {row.row}",
            )
            product.reference_numbers.append(reference)
            self.report.codes_added += 1
            self.changed.add(product.id)
        if checked and reference.type in OE_TYPES and not reference.verified:
            reference.verified, reference.verified_by, reference.verified_at = True, VERIFIED_BY, self.now
            reference.confidence = "HIGH"
            self.report.codes_checked += 1
            self.changed.add(product.id)

    def _note(self, product: Product, row: Row, key: str, code: str | None, reason: str) -> None:
        raw_id = f"OEMFILE-{product.id}-{normalize_code(key)}"[:64]
        # The parts catalogue check (app.oem_reference) may have noted the same code already.
        if any(self.session.get(CatalogReviewItem, note_id) is not None
               for note_id in (raw_id, f"OEM-{product.id}-{normalize_code(key)}"[:64])):
            return
        self.session.add(CatalogReviewItem(
            raw_id=raw_id, supplier=row.supplier.name, product_id=product.id, raw_name=row.name,
            parsed_product_name=product.name, brand=product.brand.name if product.brand else None,
            reference=code, review_reason=reason, status="TO REVIEW",
        ))
        self.session.flush()
        self.report.notes += 1

    def _ours(self, product: Product) -> str:
        return product.category.name_uz if product.category else (product.category_id or "?")

    # Rows

    def confirmed(self, product: Product, row: Row, code: str, *, add: bool,
                  file_types: str | None, source: str, types_prove: bool = True) -> None:
        verdict = self._verdict(product, code, file_types, types_prove)
        if verdict == "WRONG":
            if self._ref(product, code) is None:
                self.report.not_added += 1
            types = file_types or "?"
            self._note(product, row, code, code,
                       f"OEM {code}: autodoc.parts bu raqamni «{types}» deb ko'rsatadi, bu detal esa "
                       f"«{self._ours(product)}» — raqamni yoki detal turini tekshiring")
            return
        if add or self._ref(product, code) is not None:
            seller = next((self._ref(product, own) for own in row.seller
                           if _near(own, code) and self._ref(product, own) is not None), None)
            self._add(product, row, code, source=source, checked=verdict == "CONFIRMED", like=seller)

    def wrong_seller_code(self, product: Product, row: Row, code: str, supported: set[str]) -> None:
        reference = self._ref(product, code)
        if (reference is None or reference.type not in OE_TYPES
                or normalize_code(code) in supported
                or reference.source_supplier_id not in (None, row.supplier.id)):
            return  # not ours to change: another row or another seller gives it
        right = ", ".join(row.correct) or "topilmagan — detal yoki qutisidan oling"
        if any(_near(code, correct) for correct in row.correct) or (
            not row.correct and any(text in row.autodoc.lower() for text in _NOT_FOUND)
        ):
            duplicate = next((ref for ref in product.reference_numbers if ref is not reference
                              and ref.normalized_number == reference.normalized_number
                              and ref.type == "SUPPLIER_SKU"), None)
            if duplicate is not None:
                product.reference_numbers.remove(reference)
            else:
                reference.type, reference.verified = "SUPPLIER_SKU", False
            self.report.seller_codes_kept.append(f"{product.id} {code}")
            reason = (f"Sotuvchi kodi {code} xato yozilgan; endi OEM emas, sotuvchi kodi sifatida "
                      f"qoldi. To'g'ri OEM: {right}")
        else:
            product.reference_numbers.remove(reference)
            self.report.seller_codes_removed.append(f"{product.id} {code}")
            reason = (f"OEM {code} olib tashlandi: bu raqam boshqa detalniki "
                      f"({row.autodoc or row.note}). To'g'ri OEM: {right}")
        self.changed.add(product.id)
        self._note(product, row, code, code, reason)

    def part(self, product: Product, rows: list[Row]) -> None:
        sets = [frozenset(map(normalize_code, row.correct or row.seller)) for row in rows
                if row.status in ADDING and (row.correct or row.seller)]
        merged = any(not (a & b) for a in sets for b in sets)
        if merged:
            self.report.merged_parts.append(product.id)
            listing = "; ".join(f"{row.source} {row.row}: {', '.join(row.correct or row.seller)}"
                                for row in rows if row.correct or row.seller)
            self._note(product, rows[0], "MERGED", None,
                       f"Bu detalga turli detallarning qatorlari birlashib ketgan ({listing}). "
                       "Kodlar qo'shilmadi — detalni ajrating")
        add = not merged
        supported = {normalize_code(code) for row in rows if row.status != WRONG
                     for code in (row.correct if row.status == FIXED else [*row.correct, *row.seller])}
        for row in rows:
            if row.status in CONFIRMED:
                for code in row.correct:
                    self.confirmed(product, row, code, add=add, file_types=row.autodoc,
                                   source="SUPPLIER" if code in row.seller else "TECDOC")
                for code in row.seller:
                    if code not in row.correct:  # partly: autodoc did not list this one
                        self._note(product, row, code, code,
                                   f"OEM {code} autodoc.parts'da topilmadi — detal yoki qutisidan tekshiring")
            elif row.status == FIXED:
                # The file's autodoc column describes the seller's code: the right code's part
                # too only when the fix is a typo ("found without the 0 too").
                typos = all(own in row.correct or any(_near(own, code) for code in row.correct)
                            for own in row.seller)
                for code in row.correct:
                    self.confirmed(product, row, code, add=add, source="MANUAL",
                                   file_types=row.autodoc if typos else None)
                for code in row.seller:
                    if code not in row.correct:
                        self.wrong_seller_code(product, row, code, supported)
            elif row.status == WRONG:
                for code in row.seller:
                    self.wrong_seller_code(product, row, code, supported)
            elif row.status == NOT_ON_AUTODOC and add:
                for code in [*row.seller, *row.correct]:
                    self._add(product, row, code, source="SUPPLIER", checked=False, sellers_own=True)
            elif row.status == BY_ARTICLE:
                for code in row.correct:
                    self.confirmed(product, row, code, add=add, file_types=row.autodoc,
                                   source="TECDOC", types_prove=False)
            elif row.status in GUESSED:
                for code in row.correct:
                    self.suggest(product, row, code)
            elif row.status == CHECK:
                for code in row.correct or row.seller:
                    self._note(product, row, code, code,
                               f"OEM {code} tekshirilsin: {row.note or row.autodoc}")

    def suggest(self, product: Product, row: Row, code: str) -> None:
        normalized = normalize_code(code)
        if self._ref(product, code) is not None or self._verdict(product, code, row.autodoc) == "WRONG":
            return
        exists = self.session.scalar(select(OemSuggestion.id).where(
            OemSuggestion.product_id == product.id, OemSuggestion.normalized_number == normalized))
        if exists is not None:
            return  # already offered, or staff already decided
        note = "; ".join(filter(None, (f"{row.status}: {row.autodoc}", row.note)))
        self.session.add(OemSuggestion(
            session_id=f"file:{self.tag}"[:100], product_id=product.id, number=code,
            normalized_number=normalized, status="NEW", note=note[:1000],
        ))
        self.session.flush()
        self.report.suggestions += 1


def apply_corrections(session: Session, path: Path) -> Report:
    """Apply the file to the catalog (the caller commits)."""
    rows = read_rows(path)
    report = Report(rows=len(rows))
    suppliers = session.scalars(select(Supplier)).all()
    by_source = {source: _supplier_for(source, suppliers) for source in {row.source for row in rows}}
    raws = {
        (raw.supplier_id, raw.source_row): raw
        for raw in session.scalars(select(RawSupplierProduct).where(
            RawSupplierProduct.supplier_id.in_([supplier.id for supplier in by_source.values()])))
    }
    by_product: dict[str, list[Row]] = defaultdict(list)
    for row in rows:
        row.supplier = by_source[row.source]
        raw = raws.get((row.supplier.id, row.row))
        if raw is None or raw.product_id is None or not _same_name(row.name, raw.raw_name):
            report.not_matched.append(f"{row.source} row {row.row}: {row.name}")
            continue
        by_product[raw.product_id].append(row)
        report.rows_matched += 1
    if rows and len(report.not_matched) > MAX_UNMATCHED_SHARE * len(rows):
        raise ValueError(
            f"{len(report.not_matched)} of {len(rows)} rows do not match the sellers' lists on the "
            "site (were the lists uploaded again since the file was made?). Nothing was changed."
        )
    importer = _Importer(session, path, report)
    products = session.scalars(
        select(Product).where(Product.id.in_(list(by_product))).options(*product_loading_options())
    ).all()
    for product in products:
        importer.part(product, by_product[product.id])
    session.flush()
    for product in products:
        if product.id in importer.changed:
            refresh_product(product)
    report.parts_changed = len(importer.changed)
    return report


def main() -> None:
    from app.database import SessionLocal

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("file", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="report only, change nothing")
    args = parser.parse_args()
    with SessionLocal() as session:
        report = apply_corrections(session, args.file)
        if args.dry_run:
            session.rollback()
        else:
            session.commit()
    print(f"Rows: {report.rows}, matched to parts: {report.rows_matched}")
    print(f"OEM codes added: {report.codes_added}, marked checked: {report.codes_checked}")
    print(f"Not added (a check says another kind of part): {report.not_added}")
    print(f"Suggestions for staff: {report.suggestions}, review notes: {report.notes}")
    print(f"Parts changed: {report.parts_changed}")
    for title, items in (("Wrong seller codes removed", report.seller_codes_removed),
                         ("Seller typos kept as the seller's code", report.seller_codes_kept),
                         ("Parts made of different parts' rows (no codes added)", report.merged_parts),
                         ("Rows not matched", report.not_matched)):
        if items:
            print(f"{title}: {len(items)}")
            for item in items:
                print(f"  {item}")
    if args.dry_run:
        print("Dry run: nothing was saved.")


if __name__ == "__main__":
    main()
