"""The seller panel and the owner's control panel.

Seller panel (/seller, the seller's own login, app/seller_auth.py): their own sales, their
orders (app/fulfillment.py) and their products, where they may change a price or stock
quantity, or hide a product. Nothing about other sellers is ever returned.

Control panel (/admin, staff login): the whole business on one page - sales, orders, sellers,
every product on the site, customers - plus links to the specialist tools. Its order, customer
and seller-application actions reuse the existing admin endpoints.

Every hand-made price, stock or visibility change is written to offer_changes, so the owner
can see who changed what.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.database import get_session
from app.fulfillment import TERMINAL, UZ
from app.models import (
    Customer,
    FulfillmentGroup,
    OfferChange,
    PartRequest,
    Product,
    ReservationRequest,
    SearchEvent,
    SellerApplication,
    Supplier,
    SupplierOffer,
)
from app.normalization import normalize_text
from app.seller_auth import SellerDep

settings = get_settings()
SessionDep = Annotated[Session, Depends(get_session)]
STATIC = Path(__file__).parent / "static"
# A seller whose prices have not changed for this long is flagged to the owner.
STALE_DAYS = 14
# An open order part older than this needs a nudge.
LATE_HOURS = 48
OPEN_RESERVATION = ("REQUESTED", "CONFIRMED", "READY")


# ---------- Sales figures ----------


def _day_start(days: int) -> datetime:
    """The start (UTC) of the Uzbek calendar day `days - 1` days before today."""
    today = datetime.now(UZ).date()
    return datetime.combine(today - timedelta(days=days - 1), time.min, tzinfo=UZ).astimezone(UTC)


def _as_utc(value: datetime) -> datetime:
    # SQLite returns naive datetimes; they are stored as UTC.
    return value if value.tzinfo else value.replace(tzinfo=UTC)


class Sale(BaseModel):
    key: str
    supplier_id: int
    product_id: str
    quantity: int
    amount: Decimal | None
    currency: str
    cancelled: bool
    day: str


def _sales(session: Session, start: datetime, end: datetime | None = None,
           supplier_id: int | None = None) -> list[Sale]:
    stmt = (select(ReservationRequest, SupplierOffer)
            .join(SupplierOffer, SupplierOffer.id == ReservationRequest.supplier_offer_id)
            .where(ReservationRequest.created_at >= start))
    if end is not None:
        stmt = stmt.where(ReservationRequest.created_at < end)
    if supplier_id is not None:
        stmt = stmt.where(SupplierOffer.supplier_id == supplier_id)
    out = []
    for item, offer in session.execute(stmt):
        price = item.unit_price if item.unit_price is not None else offer.price
        # One order per seller: the seller's part of a basket counts once.
        key = (f"g{item.fulfillment_group_id}" if item.fulfillment_group_id
               else f"b{item.basket_id}:{offer.supplier_id}" if item.basket_id else f"r{item.id}")
        out.append(Sale(
            key=key, supplier_id=offer.supplier_id, product_id=item.product_id,
            quantity=item.quantity, amount=price * item.quantity if price is not None else None,
            currency=item.currency or offer.currency or "UZS", cancelled=item.status == "CANCELLED",
            day=_as_utc(item.created_at).astimezone(UZ).date().isoformat(),
        ))
    return out


class Totals(BaseModel):
    """Money is kept per currency: some sellers price in dollars."""

    amounts: dict[str, Decimal] = {}
    orders: int = 0
    items: int = 0
    cancelled: int = 0


def _totals(sales: list[Sale]) -> Totals:
    amounts: dict[str, Decimal] = defaultdict(Decimal)
    kept, dropped, items = set(), set(), 0
    for sale in sales:
        if sale.cancelled:
            dropped.add(sale.key)
            continue
        kept.add(sale.key)
        items += sale.quantity
        if sale.amount is not None:
            amounts[sale.currency] += sale.amount
    return Totals(amounts=dict(amounts), orders=len(kept), items=items, cancelled=len(dropped - kept))


class DayOut(BaseModel):
    date: str
    orders: int
    amounts: dict[str, Decimal]


def _daily(sales: list[Sale], days: int) -> list[DayOut]:
    today = datetime.now(UZ).date()
    by_day: dict[str, list[Sale]] = defaultdict(list)
    for sale in sales:
        by_day[sale.day].append(sale)
    out = []
    for offset in range(days - 1, -1, -1):
        day = (today - timedelta(days=offset)).isoformat()
        totals = _totals(by_day.get(day, []))
        out.append(DayOut(date=day, orders=totals.orders, amounts=totals.amounts))
    return out


class TopProductOut(BaseModel):
    product_id: str
    name: str
    name_ru: str | None = None
    quantity: int
    orders: int


def _top_products(session: Session, sales: list[Sale], limit: int = 5) -> list[TopProductOut]:
    quantity: dict[str, int] = defaultdict(int)
    orders: dict[str, set] = defaultdict(set)
    for sale in sales:
        if not sale.cancelled:
            quantity[sale.product_id] += sale.quantity
            orders[sale.product_id].add(sale.key)
    best = sorted(quantity, key=lambda pid: (-quantity[pid], -len(orders[pid])))[:limit]
    products = {p.id: p for p in session.scalars(select(Product).where(Product.id.in_(best)))}
    return [TopProductOut(product_id=pid, name=products[pid].name, name_ru=products[pid].name_ru,
                          quantity=quantity[pid], orders=len(orders[pid]))
            for pid in best if pid in products]


def _open_orders(session: Session, supplier_id: int | None = None) -> tuple[int, int]:
    """Order parts still to be handed over, and how many of them are older than LATE_HOURS."""
    late_before = datetime.now(UTC) - timedelta(hours=LATE_HOURS)
    groups = select(FulfillmentGroup.created_at).where(FulfillmentGroup.status.not_in(TERMINAL))
    loose = (select(ReservationRequest.created_at)
             .join(SupplierOffer, SupplierOffer.id == ReservationRequest.supplier_offer_id)
             .where(ReservationRequest.fulfillment_group_id.is_(None),
                    ReservationRequest.status.in_(OPEN_RESERVATION)))
    if supplier_id is not None:
        groups = groups.where(FulfillmentGroup.supplier_id == supplier_id)
        loose = loose.where(SupplierOffer.supplier_id == supplier_id)
    times = [_as_utc(at) for at in [*session.scalars(groups), *session.scalars(loose)]]
    return len(times), sum(at < late_before for at in times)


# ---------- Products (shared by both panels) ----------

State = Literal["all", "in_stock", "out", "hidden"]
Sort = Literal["name", "price", "stock", "updated"]


class ProductRowOut(BaseModel):
    offer_id: int
    product_id: str
    name: str
    name_ru: str | None = None
    brand: str | None = None
    sku: str | None = None
    article: str | None = None
    price: Decimal | None = None
    currency: str
    stock_qty: int | None = None
    is_active: bool
    updated_at: datetime | None = None
    supplier_id: int
    supplier_name: str


class ProductPageOut(BaseModel):
    total: int
    page: int
    pages: int
    counts: dict[str, int]
    items: list[ProductRowOut]


def _row(offer: SupplierOffer) -> ProductRowOut:
    product = offer.product
    return ProductRowOut(
        offer_id=offer.id, product_id=offer.product_id, name=product.name, name_ru=product.name_ru,
        brand=product.brand.name if product.brand else None, sku=offer.supplier_sku,
        article=product.article_number, price=offer.price, currency=offer.currency,
        stock_qty=offer.stock_qty, is_active=offer.is_active, updated_at=offer.updated_at,
        supplier_id=offer.supplier_id, supplier_name=offer.supplier.name,
    )


def _state_filter(state: State):
    return {
        "in_stock": (SupplierOffer.is_active.is_(True),
                     or_(SupplierOffer.stock_qty.is_(None), SupplierOffer.stock_qty > 0)),
        "out": (SupplierOffer.is_active.is_(True), SupplierOffer.stock_qty == 0),
        "hidden": (SupplierOffer.is_active.is_(False),),
    }.get(state, ())


def _product_page(session: Session, supplier_id: int | None, q: str | None, state: State,
                  sort: Sort, page: int, per_page: int = 50) -> ProductPageOut:
    base = select(SupplierOffer).join(Product, Product.id == SupplierOffer.product_id)
    if supplier_id is not None:
        base = base.where(SupplierOffer.supplier_id == supplier_id)
    text = (q or "").strip()[:100]
    if text:
        like = f"%{text}%"
        normalized = normalize_text(text)
        base = base.where(or_(
            Product.name.ilike(like), Product.name_ru.ilike(like), SupplierOffer.supplier_sku.ilike(like),
            Product.article_number.ilike(like),
            *([Product.search_text.ilike(f"%{normalized}%")] if normalized else []),
        ))
    counts = {}
    for key in ("all", "in_stock", "out", "hidden"):
        counts[key] = session.scalar(
            select(func.count()).select_from(base.where(*_state_filter(key)).subquery())) or 0
    stmt = base.where(*_state_filter(state))
    order = {
        "name": (Product.name, SupplierOffer.id),
        "price": (SupplierOffer.price.desc().nulls_last(), SupplierOffer.id),
        "stock": (SupplierOffer.stock_qty.asc().nulls_last(), Product.name),
        "updated": (SupplierOffer.updated_at.desc().nulls_last(), SupplierOffer.id),
    }[sort]
    total = counts[state]
    pages = max(1, -(-total // per_page))
    page = min(max(page, 1), pages)
    offers = session.scalars(
        stmt.order_by(*order).offset((page - 1) * per_page).limit(per_page)
        .options(selectinload(SupplierOffer.product).selectinload(Product.brand),
                 selectinload(SupplierOffer.supplier))
    ).all()
    return ProductPageOut(total=total, page=page, pages=pages, counts=counts,
                          items=[_row(offer) for offer in offers])


class ProductPatch(BaseModel):
    price: Decimal | None = Field(default=None, gt=0, lt=Decimal("1e12"), decimal_places=2)
    stock_qty: int | None = Field(default=None, ge=0, le=1_000_000)
    # Send stock_qty null with clear_stock to go back to "available, quantity not given".
    clear_stock: bool = False
    is_active: bool | None = None


def _plain(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    return str(value)


def _apply(session: Session, offer: SupplierOffer, payload: ProductPatch, actor: str) -> SupplierOffer:
    changes = {}
    if payload.price is not None and payload.price != offer.price:
        changes["price"] = payload.price
    if payload.clear_stock and offer.stock_qty is not None:
        changes["stock_qty"] = None
    elif payload.stock_qty is not None and payload.stock_qty != offer.stock_qty:
        changes["stock_qty"] = payload.stock_qty
    if payload.is_active is not None and payload.is_active != offer.is_active:
        if payload.is_active and offer.normalized_supplier_sku and session.scalar(
                select(SupplierOffer.id).where(
                    SupplierOffer.supplier_id == offer.supplier_id,
                    SupplierOffer.product_id == offer.product_id,
                    SupplierOffer.normalized_supplier_sku == offer.normalized_supplier_sku,
                    SupplierOffer.is_active.is_(True), SupplierOffer.id != offer.id)):
            raise HTTPException(status_code=409, detail={
                "code": "duplicate", "message": "This product is already on sale from a newer price list."})
        changes["is_active"] = payload.is_active
    now = datetime.now(UTC)
    for field, value in changes.items():
        session.add(OfferChange(offer_id=offer.id, supplier_id=offer.supplier_id, field=field,
                                old_value=_plain(getattr(offer, field)), new_value=_plain(value),
                                actor=actor, created_at=now))
        setattr(offer, field, value)
    if changes:
        # Buyers see how fresh a price is.
        offer.updated_at = now
    session.commit()
    session.refresh(offer)
    return offer


class ChangeOut(BaseModel):
    id: int
    offer_id: int
    product_id: str
    product_name: str
    supplier_id: int
    supplier_name: str
    field: str
    old_value: str | None = None
    new_value: str | None = None
    actor: str
    at: datetime


def _changes(session: Session, supplier_id: int | None = None, limit: int = 50) -> list[ChangeOut]:
    stmt = (select(OfferChange).order_by(OfferChange.id.desc()).limit(limit)
            .options(selectinload(OfferChange.offer).selectinload(SupplierOffer.product),
                     selectinload(OfferChange.offer).selectinload(SupplierOffer.supplier)))
    if supplier_id is not None:
        stmt = stmt.where(OfferChange.supplier_id == supplier_id)
    return [ChangeOut(id=change.id, offer_id=change.offer_id, product_id=change.offer.product_id,
                      product_name=change.offer.product.name, supplier_id=change.supplier_id,
                      supplier_name=change.offer.supplier.name, field=change.field,
                      old_value=change.old_value, new_value=change.new_value, actor=change.actor,
                      at=change.created_at)
            for change in session.scalars(stmt)]


# ---------- Seller panel ----------

seller_router = APIRouter(prefix=f"{settings.api_prefix}/seller-portal", tags=["Seller panel"])
Period = Annotated[int, Query(ge=1, le=90)]


class ShopOut(BaseModel):
    name: str
    phone: str | None = None
    telegram: str | None = None
    address: str | None = None
    city: str | None = None
    work_hours: str | None = None
    verified: bool = False
    reliability_score: Decimal | None = None


class SellerSummaryOut(BaseModel):
    shop: ShopOut
    # Switched off by staff: the shop is not on the site.
    on_site: bool = True
    days: int
    totals: Totals
    previous: Totals
    open_orders: int
    late_orders: int
    products: dict[str, int]
    last_price_update: datetime | None = None
    daily: list[DayOut]
    top_products: list[TopProductOut]


@seller_router.get("/summary", response_model=SellerSummaryOut)
def seller_summary(supplier: SellerDep, session: SessionDep, days: Period = 30) -> SellerSummaryOut:
    start = _day_start(days)
    sales = _sales(session, start, supplier_id=supplier.id)
    previous = _sales(session, start - timedelta(days=days), start, supplier_id=supplier.id)
    open_orders, late = _open_orders(session, supplier.id)
    counts = {}
    base = select(func.count()).select_from(SupplierOffer).where(SupplierOffer.supplier_id == supplier.id)
    for key in ("all", "in_stock", "out", "hidden"):
        counts[key] = session.scalar(base.where(*_state_filter(key))) or 0
    return SellerSummaryOut(
        shop=ShopOut(name=supplier.name, phone=supplier.phone, telegram=supplier.telegram,
                     address=supplier.address, city=supplier.city, work_hours=supplier.work_hours,
                     verified=supplier.verified_at is not None,
                     reliability_score=supplier.reliability_score),
        on_site=supplier.is_active, days=days, totals=_totals(sales), previous=_totals(previous),
        open_orders=open_orders, late_orders=late, products=counts,
        last_price_update=session.scalar(select(func.max(SupplierOffer.updated_at)).where(
            SupplierOffer.supplier_id == supplier.id, SupplierOffer.is_active.is_(True))),
        daily=_daily(sales, days), top_products=_top_products(session, sales),
    )


@seller_router.get("/products", response_model=ProductPageOut)
def seller_products(
    supplier: SellerDep, session: SessionDep,
    q: Annotated[str | None, Query(max_length=100)] = None,
    state: State = "all", sort: Sort = "name", page: Annotated[int, Query(ge=1)] = 1,
) -> ProductPageOut:
    return _product_page(session, supplier.id, q, state, sort, page)


@seller_router.patch("/products/{offer_id}", response_model=ProductRowOut)
def seller_edit_product(offer_id: int, payload: ProductPatch, supplier: SellerDep, session: SessionDep) -> ProductRowOut:
    offer = session.get(SupplierOffer, offer_id)
    # Another seller's product is not found, not forbidden.
    if offer is None or offer.supplier_id != supplier.id:
        raise HTTPException(status_code=404, detail="Product not found")
    return _row(_apply(session, offer, payload, "SELLER"))


# ---------- Owner's control panel ----------

admin_router = APIRouter(prefix="/api/admin/panel", tags=["Control panel"])


class SellerStatOut(BaseModel):
    supplier_id: int
    name: str
    totals: Totals


class OverviewOut(BaseModel):
    days: int
    totals: Totals
    previous: Totals
    open_orders: int
    late_orders: int
    daily: list[DayOut]
    top_sellers: list[SellerStatOut]
    top_products: list[TopProductOut]
    sellers: dict[str, int]
    stale_sellers: list[str]
    products: dict[str, int]
    customers: int
    new_customers: int
    searches: int
    searches_without_results: int
    new_applications: int
    open_part_requests: int
    recent_changes: list[ChangeOut]


def _last_updates(session: Session) -> dict[int, datetime | None]:
    return dict(session.execute(
        select(SupplierOffer.supplier_id, func.max(SupplierOffer.updated_at))
        .where(SupplierOffer.is_active.is_(True)).group_by(SupplierOffer.supplier_id)).all())


def _is_stale(updated: datetime | None) -> bool:
    return updated is None or _as_utc(updated) < datetime.now(UTC) - timedelta(days=STALE_DAYS)


@admin_router.get("/overview", response_model=OverviewOut)
def overview(session: SessionDep, days: Period = 7) -> OverviewOut:
    start = _day_start(days)
    sales = _sales(session, start)
    open_orders, late = _open_orders(session)
    suppliers = session.scalars(select(Supplier).order_by(Supplier.name)).all()
    names = {supplier.id: supplier.name for supplier in suppliers}
    by_seller: dict[int, list[Sale]] = defaultdict(list)
    for sale in sales:
        by_seller[sale.supplier_id].append(sale)
    top = sorted((SellerStatOut(supplier_id=sid, name=names.get(sid, "?"), totals=_totals(rows))
                  for sid, rows in by_seller.items() if _totals(rows).orders),
                 key=lambda row: (-row.totals.orders, -row.totals.amounts.get("UZS", 0)))[:5]
    updates = _last_updates(session)
    products = {}
    for key in ("all", "in_stock", "out", "hidden"):
        products[key] = session.scalar(select(func.count()).select_from(SupplierOffer)
                                       .where(*_state_filter(key))) or 0
    searches = session.execute(
        select(func.count(), func.count().filter(SearchEvent.result_count == 0))
        .where(SearchEvent.created_at >= start)).one()
    return OverviewOut(
        days=days, totals=_totals(sales),
        previous=_totals(_sales(session, start - timedelta(days=days), start)),
        open_orders=open_orders, late_orders=late, daily=_daily(sales, days),
        top_sellers=top, top_products=_top_products(session, sales),
        sellers={"all": len(suppliers), "active": sum(s.is_active for s in suppliers),
                 "verified": sum(s.verified_at is not None for s in suppliers)},
        stale_sellers=[s.name for s in suppliers if s.is_active and _is_stale(updates.get(s.id))],
        products=products,
        customers=session.scalar(select(func.count()).select_from(Customer)) or 0,
        new_customers=session.scalar(select(func.count()).select_from(Customer)
                                     .where(Customer.created_at >= start)) or 0,
        searches=searches[0], searches_without_results=searches[1],
        new_applications=session.scalar(select(func.count()).select_from(SellerApplication)
                                        .where(SellerApplication.status == "NEW")) or 0,
        open_part_requests=session.scalar(select(func.count()).select_from(PartRequest)
                                          .where(PartRequest.status == "OPEN")) or 0,
        recent_changes=_changes(session, limit=6),
    )


class SellerRowOut(BaseModel):
    id: int
    name: str
    phone: str | None = None
    telegram: str | None = None
    city: str | None = None
    address: str | None = None
    is_active: bool
    verified: bool
    reliability_score: Decimal | None = None
    products: dict[str, int]
    last_price_update: datetime | None = None
    stale: bool
    totals: Totals
    open_orders: int
    late_orders: int
    login: str | None = None
    can_log_in: bool = False
    last_login_at: datetime | None = None


@admin_router.get("/sellers", response_model=list[SellerRowOut])
def sellers(session: SessionDep, days: Period = 30) -> list[SellerRowOut]:
    sales = _sales(session, _day_start(days))
    by_seller: dict[int, list[Sale]] = defaultdict(list)
    for sale in sales:
        by_seller[sale.supplier_id].append(sale)
    counts: dict[int, dict[str, int]] = defaultdict(lambda: dict.fromkeys(("all", "in_stock", "out", "hidden"), 0))
    for key in ("all", "in_stock", "out", "hidden"):
        for supplier_id, count in session.execute(
                select(SupplierOffer.supplier_id, func.count()).where(*_state_filter(key))
                .group_by(SupplierOffer.supplier_id)):
            counts[supplier_id][key] = count
    updates = _last_updates(session)
    out = []
    for supplier in session.scalars(select(Supplier).order_by(Supplier.is_active.desc(), Supplier.name)):
        open_orders, late = _open_orders(session, supplier.id)
        out.append(SellerRowOut(
            id=supplier.id, name=supplier.name, phone=supplier.phone, telegram=supplier.telegram,
            city=supplier.city, address=supplier.address, is_active=supplier.is_active,
            verified=supplier.verified_at is not None, reliability_score=supplier.reliability_score,
            products=counts[supplier.id], last_price_update=updates.get(supplier.id),
            stale=_is_stale(updates.get(supplier.id)), totals=_totals(by_seller.get(supplier.id, [])),
            open_orders=open_orders, late_orders=late,
            login=supplier.login, can_log_in=bool(supplier.password_hash), last_login_at=supplier.last_login_at,
        ))
    return out


@admin_router.get("/products", response_model=ProductPageOut)
def all_products(
    session: SessionDep,
    supplier_id: int | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    state: State = "all", sort: Sort = "name", page: Annotated[int, Query(ge=1)] = 1,
) -> ProductPageOut:
    return _product_page(session, supplier_id, q, state, sort, page)


@admin_router.patch("/products/{offer_id}", response_model=ProductRowOut)
def edit_product(offer_id: int, payload: ProductPatch, session: SessionDep) -> ProductRowOut:
    offer = session.get(SupplierOffer, offer_id)
    if offer is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return _row(_apply(session, offer, payload, "STAFF"))


@admin_router.get("/changes", response_model=list[ChangeOut])
def changes(session: SessionDep, supplier_id: int | None = None,
            limit: Annotated[int, Query(ge=1, le=200)] = 50) -> list[ChangeOut]:
    return _changes(session, supplier_id, limit)


pages_router = APIRouter(include_in_schema=False)


@pages_router.get("/admin/panel")
def control_panel_page() -> FileResponse:
    return FileResponse(STATIC / "control.html")
