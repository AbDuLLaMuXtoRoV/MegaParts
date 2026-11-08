"""Part names in Uzbek and Russian: layer 6 of the VIN decoder plan (docs/vin-decoder.md).

Names belong to part types, not part numbers: one reviewed type names every part in it. Each type
has four names (Uzbek Latin, Uzbek Cyrillic, Russian, English); the Cyrillic one starts
machine-made (app.normalization.uzbek_cyrillic). A native speaker reviews the types customers
meet most first, and a type stays marked "not reviewed" until then. Search words (spoken and
misspelled forms such as "kalodka") are search aliases pointing at the type's Uzbek name.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import COOKIE_NAME, session_user
from app.catalog import refresh_products
from app.config import get_settings
from app.database import get_session
from app.models import Category, Product, RawSupplierProduct, SearchAlias, SupplierOffer
from app.normalization import normalize_text, uzbek_cyrillic

router = APIRouter(prefix="/api/admin/part-names", tags=["Part names"])
SessionDep = Annotated[Session, Depends(get_session)]
SELLER_WORDS = 4


def _staff(request: Request) -> str:
    return session_user(get_settings(), request.cookies.get(COOKIE_NAME)) or "staff"


def _counts(session: Session) -> tuple[Counter, Counter]:
    parts = Counter(dict(session.execute(
        select(Product.category_id, func.count(Product.id)).where(Product.is_searchable.is_(True))
        .group_by(Product.category_id)
    ).all()))
    offers = Counter(dict(session.execute(
        select(Product.category_id, func.count(SupplierOffer.id))
        .join(SupplierOffer, SupplierOffer.product_id == Product.id)
        .where(Product.is_searchable.is_(True), SupplierOffer.is_active.is_(True))
        .group_by(Product.category_id)
    ).all()))
    return parts, offers


def _seller_words(session: Session) -> dict[str, list[str]]:
    """How sellers write each type in their price lists, most common first."""
    counted: dict[str, Counter] = defaultdict(Counter)
    for category_id, raw_name in session.execute(
        select(Product.category_id, RawSupplierProduct.raw_name)
        .join(RawSupplierProduct, RawSupplierProduct.product_id == Product.id)
        .where(Product.category_id.is_not(None))
    ):
        if raw_name and raw_name.strip():
            counted[category_id][" ".join(raw_name.split())] += 1
    return {category_id: [name for name, _ in words.most_common(SELLER_WORDS)] for category_id, words in counted.items()}


def _search_words(session: Session) -> dict[str, list[dict]]:
    words: dict[str, list[dict]] = defaultdict(list)
    for alias in session.scalars(select(SearchAlias).where(SearchAlias.kind == "product").order_by(SearchAlias.id)):
        words[normalize_text(alias.canonical)].append({"id": alias.id, "word": alias.alias})
    return words


def _type_out(category: Category, groups: dict[str, Category], parts: Counter, offers: Counter,
              sellers: dict, words: dict) -> dict:
    group = groups.get(category.parent_id)
    return {
        "id": category.id, "group": group.name_uz if group else None, "is_group": not category.is_leaf,
        "name_uz": category.name_uz, "name_uz_cyrl": category.name_uz_cyrl, "name_ru": category.name_ru,
        "name_en": category.name_en, "cyrillic_suggestion": uzbek_cyrillic(category.name_uz),
        "reviewed_at": category.names_reviewed_at, "reviewed_by": category.names_reviewed_by,
        "parts": parts.get(category.id, 0), "offers": offers.get(category.id, 0),
        "seller_words": sellers.get(category.id, []),
        "search_words": words.get(normalize_text(category.name_uz), []),
    }


@router.get("")
def list_types(session: SessionDep) -> dict:
    """Every part type, the ones customers meet most first (most sellers' offers, then parts)."""
    categories = list(session.scalars(select(Category)))
    groups = {category.id: category for category in categories}
    parts, offers = _counts(session)
    sellers, words = _seller_words(session), _search_words(session)
    categories.sort(key=lambda category: (not category.is_leaf, -offers.get(category.id, 0),
                                          -parts.get(category.id, 0), category.name_uz))
    types = [_type_out(category, groups, parts, offers, sellers, words) for category in categories]
    leaves = [item for item in types if not item["is_group"]]
    return {
        "types": types, "reviewed": sum(item["reviewed_at"] is not None for item in leaves), "total": len(leaves),
        "groups_reviewed": sum(item["reviewed_at"] is not None for item in types if item["is_group"]),
        "groups": len(types) - len(leaves),
    }


class NamesIn(BaseModel):
    name_uz: str = Field(min_length=1, max_length=300)
    name_uz_cyrl: str | None = Field(default=None, max_length=300)
    name_ru: str | None = Field(default=None, max_length=300)
    name_en: str | None = Field(default=None, max_length=300)
    reviewed: bool = False


@router.put("/{category_id}")
def save_names(category_id: str, payload: NamesIn, request: Request, session: SessionDep) -> dict:
    """Saves the four names; "reviewed" marks them checked by a native speaker (or unmarks them)."""
    category = session.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Unknown part type")
    clean = lambda value: " ".join((value or "").split()) or None
    old_uz = category.name_uz
    category.name_uz = clean(payload.name_uz)
    category.name_uz_cyrl = clean(payload.name_uz_cyrl) or uzbek_cyrillic(category.name_uz)
    category.name_ru, category.name_en = clean(payload.name_ru), clean(payload.name_en)
    now = datetime.now(UTC)
    category.names_updated_at = now
    if payload.reviewed:
        category.names_reviewed_at, category.names_reviewed_by = now, _staff(request)
    else:
        category.names_reviewed_at = category.names_reviewed_by = None
    if normalize_text(old_uz) != normalize_text(category.name_uz):
        # Search words follow the type to its new name.
        for alias in session.scalars(select(SearchAlias).where(SearchAlias.kind == "product")):
            if normalize_text(alias.canonical) == normalize_text(old_uz):
                alias.canonical = category.name_uz
    # Parts carry their type's names for search.
    refresh_products(session, session.scalars(select(Product.id).where(Product.category_id == category.id)).all())
    session.commit()
    groups = {item.id: item for item in session.scalars(select(Category))}
    parts, offers = _counts(session)
    return _type_out(category, groups, parts, offers, _seller_words(session), _search_words(session))


class WordIn(BaseModel):
    word: str = Field(min_length=2, max_length=200)


@router.post("/{category_id}/words", status_code=201)
def add_word(category_id: str, payload: WordIn, session: SessionDep) -> dict:
    """A word customers type for this type ("kalodka", "амортизатор"): search finds the type."""
    category = session.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Unknown part type")
    word = normalize_text(payload.word)
    if not word or word == normalize_text(category.name_uz):
        raise HTTPException(status_code=422, detail="Type a different word")
    taken = session.scalar(select(SearchAlias).where(SearchAlias.kind == "product", SearchAlias.alias == word))
    if taken is not None:
        raise HTTPException(status_code=409, detail=f"“{word}” already leads to “{taken.canonical}”")
    alias = SearchAlias(kind="product", alias=word, canonical=category.name_uz, source_query="part-names page")
    session.add(alias)
    session.commit()
    return {"id": alias.id, "word": alias.alias}


@router.delete("/words/{alias_id}", status_code=204)
def remove_word(alias_id: int, session: SessionDep) -> None:
    alias = session.get(SearchAlias, alias_id)
    if alias is None or alias.kind != "product":
        raise HTTPException(status_code=404, detail="Unknown search word")
    session.delete(alias)
    session.commit()
