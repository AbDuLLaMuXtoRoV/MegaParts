"""Delivery and self-pickup.

A basket sent with delivery details becomes an order, split into one group per seller. Each
group is either DELIVERY (a courier brings it, through app/delivery_providers.py) or PICKUP
(the buyer collects it from the seller's place), and has its own status and history: one
seller can be ready while another is still preparing. The order is complete only when every
group is delivered, collected or cancelled.

Who moves a group on:
- the seller, logged in to their panel (/seller, app/seller_auth.py);
- staff, in Admin -> Delivery (/admin/delivery), for any correction;
- the delivery provider, through its webhook or a tracking refresh;
- the buyer, who can cancel a part until it has left the seller.

The reservations in a group follow its status (ready, completed, cancelled), so the existing
reservation list, staff requests page and seller reliability stay right.
"""

from __future__ import annotations

import itertools
import math
from datetime import UTC, date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import quote, urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.accounts import CustomerDep, mine, owns
from app.config import get_settings
from app.database import get_session
from app.delivery_providers import (
    DELIVERY_STATUSES,
    DeliveryProviderError,
    DeliveryRequest,
    Place,
    get_provider,
)
from app.models import (
    CustomerNotification,
    CustomerOrder,
    Delivery,
    DeliveryAddress,
    DeliveryClosedDate,
    DeliverySettings,
    DeliveryTimeSlot,
    DeliveryWebhookEvent,
    FulfillmentGroup,
    FulfillmentStatusEvent,
    PickupLocation,
    ReservationRequest,
    Supplier,
    SupplierOffer,
)
from app.schemas import AddressIn, FulfillmentIn
from app.seller_auth import SellerDep
from app.tg_app import TelegramNotifier

settings = get_settings()
SessionDep = Annotated[Session, Depends(get_session)]
STATIC = Path(__file__).parent / "static"
# Uzbekistan keeps UTC+5 all year.
UZ = timezone(timedelta(hours=5))

REGIONS = (
    "Toshkent shahri", "Toshkent viloyati", "Andijon", "Buxoro", "Farg‘ona", "Jizzax",
    "Xorazm", "Namangan", "Navoiy", "Qashqadaryo", "Qoraqalpog‘iston Respublikasi",
    "Samarqand", "Sirdaryo", "Surxondaryo",
)

# ---------- Statuses ----------

PICKUP_STATUSES = ("PREPARING", "READY_FOR_PICKUP", "COLLECTED", "PICKUP_DELAYED", "CANCELLED")
PICKUP_FLOW = ("PREPARING", "READY_FOR_PICKUP", "COLLECTED")
DELIVERY_FLOW = ("ORDER_PLACED", "PROCESSING", "PREPARING_SHIPMENT", "READY_FOR_COURIER",
                 "PICKED_UP", "IN_TRANSIT", "ARRIVING", "DELIVERED")
STATUSES = {"PICKUP": PICKUP_STATUSES, "DELIVERY": DELIVERY_STATUSES}
FIRST_STATUS = {"PICKUP": "PREPARING", "DELIVERY": "ORDER_PLACED"}
DONE = ("COLLECTED", "DELIVERED")
TERMINAL = (*DONE, "CANCELLED")
# The steps a seller or courier normally takes; staff may set any status to correct one.
TRANSITIONS = {
    "PREPARING": {"READY_FOR_PICKUP", "PICKUP_DELAYED", "CANCELLED"},
    "PICKUP_DELAYED": {"PREPARING", "READY_FOR_PICKUP", "CANCELLED"},
    "READY_FOR_PICKUP": {"COLLECTED", "PICKUP_DELAYED", "CANCELLED"},
    "ORDER_PLACED": {"PROCESSING", "PREPARING_SHIPMENT", "READY_FOR_COURIER", "DELIVERY_FAILED", "CANCELLED"},
    "PROCESSING": {"PREPARING_SHIPMENT", "READY_FOR_COURIER", "DELIVERY_FAILED", "CANCELLED"},
    "PREPARING_SHIPMENT": {"READY_FOR_COURIER", "DELIVERY_FAILED", "CANCELLED"},
    "READY_FOR_COURIER": {"PICKED_UP", "DELIVERY_FAILED", "CANCELLED"},
    "PICKED_UP": {"IN_TRANSIT", "ARRIVING", "DELIVERED", "DELIVERY_FAILED"},
    "IN_TRANSIT": {"ARRIVING", "DELIVERED", "DELIVERY_FAILED"},
    "ARRIVING": {"DELIVERED", "DELIVERY_FAILED"},
    "DELIVERY_FAILED": {"PROCESSING", "READY_FOR_COURIER", "CANCELLED"},
}
# The buyer may cancel a part until it has left the seller.
BUYER_CANCELLABLE = {"PREPARING", "PICKUP_DELAYED", "READY_FOR_PICKUP", "ORDER_PLACED",
                     "PROCESSING", "PREPARING_SHIPMENT", "READY_FOR_COURIER", "DELIVERY_FAILED"}
# Address and delivery day can change until a courier has the part.
BEFORE_COURIER = {"ORDER_PLACED", "PROCESSING", "PREPARING_SHIPMENT", "READY_FOR_COURIER",
                  "DELIVERY_FAILED"}
SELLER_STATUSES = {
    "PICKUP": {"PREPARING", "READY_FOR_PICKUP", "PICKUP_DELAYED", "COLLECTED"},
    "DELIVERY": {"PROCESSING", "PREPARING_SHIPMENT", "READY_FOR_COURIER"},
}
# What a reservation in the group becomes.
RESERVATION_STATUS = {
    "PROCESSING": "CONFIRMED", "PREPARING_SHIPMENT": "CONFIRMED", "PICKUP_DELAYED": "CONFIRMED",
    "READY_FOR_PICKUP": "READY", "READY_FOR_COURIER": "READY", "PICKED_UP": "READY",
    "IN_TRANSIT": "READY", "ARRIVING": "READY",
    "COLLECTED": "COMPLETED", "DELIVERED": "COMPLETED", "CANCELLED": "CANCELLED",
}


class FulfillmentError(ValueError):
    """A request the rules refuse; `code` is for the page, the message for people."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _refuse(error: FulfillmentError, status: int = 422) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": error.code, "message": str(error)})


# ---------- Delivery schedule ----------


def schedule_settings(session: Session) -> DeliverySettings:
    row = session.get(DeliverySettings, 1)
    if row is None:
        row = DeliverySettings(id=1, enabled=True, fee=Decimal(0), currency="UZS",
                               min_prep_hours=24, days_ahead=14, weekdays="123456")
        session.add(row)
        session.flush()
    return row


def slot_label(slot: DeliveryTimeSlot) -> str:
    return f"{slot.start_time}–{slot.end_time}"


def delivery_calendar(session: Session, now: datetime | None = None) -> list[tuple[date, list[DeliveryTimeSlot]]]:
    """Days a courier can come, each with the time windows still open on it. Past days, days
    before sellers have had their preparation time, closed days and days off are left out."""
    config = schedule_settings(session)
    if not config.enabled:
        return []
    now = (now or datetime.now(UTC)).astimezone(UZ)
    earliest = now + timedelta(hours=config.min_prep_hours)
    closed = set(session.scalars(select(DeliveryClosedDate.day)))
    slots = session.scalars(
        select(DeliveryTimeSlot).where(DeliveryTimeSlot.is_active.is_(True))
        .order_by(DeliveryTimeSlot.sort_order, DeliveryTimeSlot.start_time)
    ).all()
    days = []
    for offset in range(config.days_ahead + 1):
        day = now.date() + timedelta(days=offset)
        weekday = str(day.isoweekday())
        if weekday not in config.weekdays or day in closed:
            continue
        if slots:
            open_slots = [slot for slot in slots if weekday in slot.weekdays
                          and datetime.combine(day, time.fromisoformat(slot.start_time), UZ) >= earliest]
            if open_slots:
                days.append((day, open_slots))
        elif day > now.date() and day >= earliest.date():
            days.append((day, []))
    return days


def check_schedule(session: Session, preferred: date | None, slot_id: int | None) -> DeliveryTimeSlot | None:
    if preferred is None:
        raise FulfillmentError("date_required", "Choose a delivery day")
    days = dict(delivery_calendar(session))
    if preferred not in days:
        raise FulfillmentError("date_unavailable", "Couriers cannot come on that day; choose another")
    slots = days[preferred]
    if not slots:
        return None
    slot = next((slot for slot in slots if slot.id == slot_id), None)
    if slot is None:
        raise FulfillmentError("slot_unavailable", "Choose one of the open time windows for that day")
    return slot


# ---------- Orders ----------


def _default_location(session: Session, supplier_id: int, chosen: int | None) -> PickupLocation | None:
    locations = session.scalars(
        select(PickupLocation).where(PickupLocation.supplier_id == supplier_id,
                                     PickupLocation.is_active.is_(True))
        .order_by(PickupLocation.is_default.desc(), PickupLocation.id)
    ).all()
    if chosen is not None:
        location = next((location for location in locations if location.id == chosen), None)
        if location is None:
            raise FulfillmentError("location_unknown", "That pickup place is not this seller's")
        return location
    return locations[0] if locations else None


def _history(group: FulfillmentGroup, status: str, actor: str, note: str | None = None) -> None:
    group.history.append(FulfillmentStatusEvent(status=status, actor=actor, note=note,
                                                created_at=datetime.now(UTC)))


def create_order(session: Session, session_id: str, basket_id: str, details: FulfillmentIn,
                 reservations: list[ReservationRequest], offers: dict[int, SupplierOffer],
                 customer_id: int | None = None) -> CustomerOrder:
    """Split the basket by seller and record how each part reaches the buyer (not committed)."""
    by_supplier: dict[int, list[ReservationRequest]] = {}
    for reservation in reservations:
        by_supplier.setdefault(offers[reservation.supplier_offer_id].supplier_id, []).append(reservation)
    methods = {supplier_id: details.seller_methods.get(supplier_id, details.method)
               for supplier_id in by_supplier}
    slot = None
    if "DELIVERY" in methods.values():
        if not schedule_settings(session).enabled:
            raise FulfillmentError("delivery_off", "Delivery is not available right now")
        if details.address is None:
            raise FulfillmentError("address_required", "A delivery needs the address")
        slot = check_schedule(session, details.preferred_date, details.time_slot_id)
    now = datetime.now(UTC)
    order = CustomerOrder(session_id=session_id, basket_id=basket_id, customer_id=customer_id,
                          customer_name=details.customer_name.strip(), phone=details.phone,
                          status="OPEN", created_at=now, updated_at=now)
    if "DELIVERY" in methods.values():
        order.address = DeliveryAddress(**details.address.model_dump(), updated_at=now)
    for supplier_id, items in by_supplier.items():
        method = methods[supplier_id]
        group = FulfillmentGroup(supplier_id=supplier_id, method=method, status=FIRST_STATUS[method],
                                 created_at=now, updated_at=now)
        if method == "PICKUP":
            group.pickup_location = _default_location(
                session, supplier_id, details.pickup_locations.get(supplier_id))
        else:
            group.preferred_date = details.preferred_date
            group.time_slot_id = slot.id if slot else None
            group.time_slot_label = slot_label(slot) if slot else None
            group.delivery = Delivery(provider=get_provider().name, created_at=now, updated_at=now)
        _history(group, group.status, "BUYER")
        order.groups.append(group)
        group.items.extend(items)
    session.add(order)
    session.flush()
    order.number = f"MP-{order.id:06d}"
    return order


def _place_of(group: FulfillmentGroup) -> Place:
    location = group.pickup_location
    supplier = group.supplier
    if location is not None:
        return Place(name=f"{supplier.name} — {location.name}", address=location.address,
                     phone=location.phone or supplier.phone,
                     latitude=location.latitude, longitude=location.longitude)
    return Place(name=supplier.name, address=supplier.address or "", phone=supplier.phone)


def _address_text(address: DeliveryAddress) -> str:
    parts = [address.region, address.district, address.street, address.building]
    if address.apartment:
        parts.append(f"kv. {address.apartment}")
    return ", ".join(part for part in parts if part)


def book_delivery(session: Session, group: FulfillmentGroup) -> bool:
    """Send one seller's part to the delivery provider. A failure is kept for staff; the order
    stays as it is and can be sent again."""
    delivery = group.delivery
    if delivery is None or delivery.external_id:
        return False
    order = group.order
    if group.pickup_location is None:
        group.pickup_location = _default_location(session, group.supplier_id, None)
    provider = get_provider(delivery.provider)
    config = schedule_settings(session)
    request = DeliveryRequest(
        reference=f"{order.number}-{group.id}", recipient_name=order.customer_name,
        recipient_phone=order.phone, pickup=_place_of(group),
        destination=Place(name=order.customer_name, address=_address_text(order.address),
                          phone=order.phone),
        preferred_date=group.preferred_date, preferred_slot=group.time_slot_label,
        items=[(item.product.name, item.quantity) for item in group.items],
        note=order.address.courier_note,
    )
    now = datetime.now(UTC)
    delivery.attempts += 1
    delivery.updated_at = now
    base_fee = config.fee if config.fee and config.fee > 0 else None
    try:
        quote_ = provider.quote(request, base_fee, config.currency)
        booking = provider.create(request)
    except (DeliveryProviderError, NotImplementedError) as error:
        delivery.last_error = str(error) or type(error).__name__
        return False
    delivery.external_id = booking.external_id
    delivery.tracking_number = booking.tracking_number
    delivery.fee, delivery.currency = quote_.fee, quote_.currency
    delivery.confirmed_date, delivery.confirmed_slot = booking.confirmed_date, booking.confirmed_slot
    delivery.last_error = None
    if booking.status != group.status and booking.status in DELIVERY_STATUSES:
        set_status(session, group, booking.status, "PROVIDER")
    return True


def order_status(order: CustomerOrder) -> str:
    """Complete only when every seller's part is finished."""
    if all(group.status in TERMINAL for group in order.groups):
        return "CANCELLED" if all(group.status == "CANCELLED" for group in order.groups) else "COMPLETED"
    return "OPEN"


def set_status(session: Session, group: FulfillmentGroup, status: str, actor: str,
               note: str | None = None) -> None:
    """Move one seller's part on; the reservations, the order and the buyer follow."""
    from app.reservations import recompute_reliability

    if status not in STATUSES[group.method]:
        raise FulfillmentError("status_unknown", f"{status} is not a {group.method.lower()} status")
    if status == group.status:
        return
    if actor in ("SELLER", "BUYER", "PROVIDER"):
        allowed = TRANSITIONS.get(group.status, set())
        if actor == "PROVIDER" and status in DELIVERY_FLOW and group.status in DELIVERY_FLOW:
            # A courier service may report a later step without the ones before it.
            allowed = allowed | set(DELIVERY_FLOW[DELIVERY_FLOW.index(group.status) + 1:])
        if status not in allowed:
            raise FulfillmentError("status_step", f"Cannot go from {group.status} to {status}")
        if actor == "SELLER" and status not in SELLER_STATUSES[group.method]:
            raise FulfillmentError("status_seller", "Sellers cannot set that status")
        if actor == "BUYER" and (status != "CANCELLED" or group.status not in BUYER_CANCELLABLE):
            raise FulfillmentError("status_buyer", "This part can no longer be cancelled")
    now = datetime.now(UTC)
    group.status = status
    group.updated_at = now
    _history(group, status, actor, note)
    target = RESERVATION_STATUS.get(status)
    touched = False
    for item in group.items:
        if target and item.status != "CANCELLED" and item.status != target:
            item.status, item.updated_at = target, now
            if target == "COMPLETED" and item.outcome is None:
                item.outcome = "HONOURED"
                touched = True
    if touched:
        session.flush()
        recompute_reliability(session, group.supplier_id)
    if status == "CANCELLED" and group.delivery and group.delivery.external_id and actor != "PROVIDER":
        try:
            get_provider(group.delivery.provider).cancel(group.delivery.external_id)
        except (DeliveryProviderError, NotImplementedError) as error:
            group.delivery.last_error = f"Cancel not sent to the courier service: {error}"
    order = group.order
    order.status = order_status(order)
    order.updated_at = now
    if actor != "BUYER":
        notify(session, order, group, status)


# ---------- Notifications ----------


class WebsiteNotifier:
    """Shows the change on the site (the buyer's orders page)."""

    def send(self, session: Session, order: CustomerOrder, group: FulfillmentGroup, status: str) -> None:
        session.add(CustomerNotification(session_id=order.session_id, order_id=order.id,
                                         group_id=group.id, status=status,
                                         created_at=datetime.now(UTC)))


# The site's orders page, and the bot for buyers with Telegram (app/tg_app.py). An SMS or
# e-mail notifier goes here too (same `send`).
NOTIFIERS = [WebsiteNotifier(), TelegramNotifier()]


def notify(session: Session, order: CustomerOrder, group: FulfillmentGroup, status: str) -> None:
    for notifier in NOTIFIERS:
        notifier.send(session, order, group, status)


def cancelled_items(session: Session, reservations: list[ReservationRequest]) -> None:
    """A buyer cancelled parts one by one: a seller's part with nothing left is cancelled too."""
    group_ids = {item.fulfillment_group_id for item in reservations if item.fulfillment_group_id}
    for group in session.scalars(select(FulfillmentGroup).where(FulfillmentGroup.id.in_(group_ids))):
        if group.status not in TERMINAL and all(item.status == "CANCELLED" for item in group.items):
            try:
                set_status(session, group, "CANCELLED", "BUYER")
            except FulfillmentError:
                pass


# ---------- Pickup route ----------


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Straight-line distance; roads are longer, so it is shown as such."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def plan_route(points: list[tuple[float, float]], start: tuple[float, float] | None = None) -> list[int]:
    """The visiting order with the shortest straight-line path, from `start` when given."""
    if len(points) <= 1:
        return list(range(len(points)))

    def length(order: tuple[int, ...]) -> float:
        path = ([start] if start else []) + [points[index] for index in order]
        return sum(_km(path[i], path[i + 1]) for i in range(len(path) - 1))

    if len(points) <= 7:
        return list(min(itertools.permutations(range(len(points))), key=length))
    remaining = set(range(len(points)))
    current = start or points[0]
    route = []
    while remaining:
        nearest = min(remaining, key=lambda index: _km(current, points[index]))
        route.append(nearest)
        remaining.remove(nearest)
        current = points[nearest]
    return route


def _coords(location: PickupLocation | None) -> tuple[float, float] | None:
    if location is None or location.latitude is None or location.longitude is None:
        return None
    return float(location.latitude), float(location.longitude)


def _destination(location: PickupLocation | None, supplier: Supplier) -> str:
    coords = _coords(location)
    if coords:
        return f"{coords[0]:.6f},{coords[1]:.6f}"
    return ", ".join(filter(None, [location.address if location else supplier.address,
                                   location.city if location else supplier.city]))


def directions_url(location: PickupLocation | None, supplier: Supplier) -> str | None:
    destination = _destination(location, supplier)
    if not destination:
        return None
    return "https://www.google.com/maps/dir/?" + urlencode({"api": 1, "destination": destination})


# ---------- What the pages see ----------


class LocationOut(BaseModel):
    id: int | None = None
    name: str
    address: str | None = None
    city: str | None = None
    district: str | None = None
    phone: str | None = None
    work_hours: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    map_url: str | None = None
    instructions: str | None = None
    directions_url: str | None = None
    # No place set up yet: the seller's own address and phone stand in.
    from_seller: bool = False


def location_out(location: PickupLocation | None, supplier: Supplier) -> LocationOut:
    if location is None:
        return LocationOut(name=supplier.name, address=supplier.address, city=supplier.city,
                           phone=supplier.phone, work_hours=supplier.work_hours,
                           map_url=supplier.map_url, from_seller=True,
                           directions_url=directions_url(None, supplier))
    coords = _coords(location)
    return LocationOut(
        id=location.id, name=location.name, address=location.address, city=location.city,
        district=location.district, phone=location.phone or supplier.phone,
        work_hours=location.work_hours or supplier.work_hours,
        latitude=coords[0] if coords else None, longitude=coords[1] if coords else None,
        map_url=location.map_url, instructions=location.instructions,
        directions_url=directions_url(location, supplier),
    )


class ItemOut(BaseModel):
    reservation_id: int
    product_id: str
    name: str
    name_ru: str | None = None
    name_en: str | None = None
    quantity: int
    price: Decimal | None = None
    currency: str | None = None
    status: str


class EventOut(BaseModel):
    status: str
    actor: str
    note: str | None = None
    at: datetime


class DeliveryOut(BaseModel):
    provider: str
    tracking_number: str | None = None
    fee: Decimal | None = None
    currency: str | None = None
    confirmed_date: date | None = None
    confirmed_slot: str | None = None
    # Booked with the courier service; when False the request is still on its way to them.
    booked: bool = False


class GroupOut(BaseModel):
    id: int
    method: str
    status: str
    supplier_id: int
    supplier_name: str
    supplier_phone: str | None = None
    supplier_telegram: str | None = None
    location: LocationOut | None = None
    items: list[ItemOut]
    preferred_date: date | None = None
    time_slot_label: str | None = None
    delivery: DeliveryOut | None = None
    history: list[EventOut]
    can_cancel: bool = False


class AddressOut(BaseModel):
    region: str
    district: str
    street: str
    building: str
    apartment: str | None = None
    details: str | None = None
    courier_note: str | None = None


class OrderOut(BaseModel):
    number: str
    status: str
    created_at: datetime
    customer_name: str
    phone: str
    address: AddressOut | None = None
    groups: list[GroupOut]
    groups_done: int
    groups_ready: int
    can_change_address: bool = False


def _item_out(item: ReservationRequest) -> ItemOut:
    offer = item.supplier_offer
    return ItemOut(reservation_id=item.id, product_id=item.product_id, name=item.product.name,
                   name_ru=item.product.name_ru, name_en=item.product.name_en,
                   quantity=item.quantity,
                   price=item.unit_price if item.unit_price is not None else offer.price,
                   currency=item.currency or offer.currency,
                   status=item.status)


def group_out(group: FulfillmentGroup) -> GroupOut:
    delivery = group.delivery
    return GroupOut(
        id=group.id, method=group.method, status=group.status, supplier_id=group.supplier_id,
        supplier_name=group.supplier.name, supplier_phone=group.supplier.phone,
        supplier_telegram=group.supplier.telegram,
        location=location_out(group.pickup_location, group.supplier) if group.method == "PICKUP" else None,
        items=[_item_out(item) for item in group.items],
        preferred_date=group.preferred_date, time_slot_label=group.time_slot_label,
        delivery=DeliveryOut(provider=delivery.provider, tracking_number=delivery.tracking_number,
                             fee=delivery.fee, currency=delivery.currency,
                             confirmed_date=delivery.confirmed_date,
                             confirmed_slot=delivery.confirmed_slot,
                             booked=bool(delivery.external_id)) if delivery else None,
        history=[EventOut(status=event.status, actor=event.actor, at=event.created_at,
                          note=event.note if event.actor in ("BUYER", "SYSTEM") else None)
                 for event in group.history],
        can_cancel=group.status in BUYER_CANCELLABLE,
    )


def order_out(order: CustomerOrder) -> OrderOut:
    deliveries = [group for group in order.groups if group.method == "DELIVERY"]
    return OrderOut(
        number=order.number, status=order.status, created_at=order.created_at,
        customer_name=order.customer_name, phone=order.phone,
        address=AddressOut.model_validate(order.address, from_attributes=True) if order.address else None,
        groups=[group_out(group) for group in order.groups],
        groups_done=sum(group.status in DONE for group in order.groups),
        groups_ready=sum(group.status in ("READY_FOR_PICKUP", "ARRIVING") for group in order.groups),
        can_change_address=bool(deliveries) and all(group.status in BEFORE_COURIER for group in deliveries),
    )


def _order_options():
    return (
        selectinload(CustomerOrder.address),
        selectinload(CustomerOrder.groups).selectinload(FulfillmentGroup.supplier),
        selectinload(CustomerOrder.groups).selectinload(FulfillmentGroup.pickup_location),
        selectinload(CustomerOrder.groups).selectinload(FulfillmentGroup.delivery),
        selectinload(CustomerOrder.groups).selectinload(FulfillmentGroup.history),
        selectinload(CustomerOrder.groups).selectinload(FulfillmentGroup.items)
        .selectinload(ReservationRequest.product),
        selectinload(CustomerOrder.groups).selectinload(FulfillmentGroup.items)
        .selectinload(ReservationRequest.supplier_offer),
    )


def _buyer_order(session: Session, number: str, session_id: str, customer=None) -> CustomerOrder:
    order = session.scalar(select(CustomerOrder).where(CustomerOrder.number == number)
                           .options(*_order_options()))
    # Someone else's order looks the same as one that does not exist.
    if order is None or not owns(customer, session_id, order):
        raise HTTPException(status_code=404, detail="Order not found")
    return order


# ---------- Buyers ----------

public_router = APIRouter(prefix=settings.api_prefix, tags=["Delivery and pickup"])
SessionIdQuery = Annotated[str, Query(min_length=8, max_length=100)]


class SlotOut(BaseModel):
    id: int
    label: str


class DayOut(BaseModel):
    date: date
    slots: list[SlotOut]


class SellerOptionsOut(BaseModel):
    supplier_id: int
    supplier_name: str
    locations: list[LocationOut]


class DeliveryOptionsOut(BaseModel):
    delivery_available: bool
    fee: Decimal | None = None  # per seller's part; None: the courier service prices it
    currency: str
    min_prep_hours: int
    days: list[DayOut]
    regions: list[str]
    sellers: list[SellerOptionsOut]


@public_router.get("/delivery/options", response_model=DeliveryOptionsOut)
def delivery_options(
    session: SessionDep,
    offers: Annotated[str, Query(max_length=600, pattern=r"^\d+(,\d+)*$")] = "",
) -> DeliveryOptionsOut:
    """What checkout offers: delivery days and windows, the fee, and each seller's pickup places."""
    config = schedule_settings(session)
    days = delivery_calendar(session)
    supplier_ids = list(dict.fromkeys(session.scalars(
        select(SupplierOffer.supplier_id).where(SupplierOffer.id.in_(
            [int(value) for value in offers.split(",")[:60]] if offers else []))
    )))
    sellers = []
    for supplier in session.scalars(select(Supplier).where(Supplier.id.in_(supplier_ids))):
        locations = session.scalars(
            select(PickupLocation).where(PickupLocation.supplier_id == supplier.id,
                                         PickupLocation.is_active.is_(True))
            .order_by(PickupLocation.is_default.desc(), PickupLocation.id)
        ).all()
        sellers.append(SellerOptionsOut(
            supplier_id=supplier.id, supplier_name=supplier.name,
            locations=[location_out(location, supplier) for location in locations]
            or [location_out(None, supplier)],
        ))
    sellers.sort(key=lambda seller: supplier_ids.index(seller.supplier_id))
    session.commit()  # the settings row, when it was just created
    return DeliveryOptionsOut(
        delivery_available=config.enabled and bool(days), fee=config.fee if config.fee > 0 else None,
        currency=config.currency, min_prep_hours=config.min_prep_hours,
        days=[DayOut(date=day, slots=[SlotOut(id=slot.id, label=slot_label(slot)) for slot in slots])
              for day, slots in days],
        regions=list(REGIONS), sellers=sellers,
    )


class OrderSummaryOut(BaseModel):
    number: str
    status: str
    created_at: datetime
    groups: list[GroupOut]
    groups_done: int


@public_router.get("/orders", response_model=list[OrderSummaryOut])
def my_orders(session: SessionDep, session_id: SessionIdQuery, customer: CustomerDep) -> list[OrderSummaryOut]:
    orders = session.scalars(
        select(CustomerOrder).where(mine(CustomerOrder, customer, session_id))
        .options(*_order_options()).order_by(CustomerOrder.created_at.desc()).limit(30)
    ).all()
    return [OrderSummaryOut(number=order.number, status=order.status, created_at=order.created_at,
                            groups=[group_out(group) for group in order.groups],
                            groups_done=sum(group.status in DONE for group in order.groups))
            for order in orders]


@public_router.get("/orders/{number}", response_model=OrderOut)
def order_detail(number: str, session: SessionDep, session_id: SessionIdQuery,
                 customer: CustomerDep) -> OrderOut:
    return order_out(_buyer_order(session, number, session_id, customer))


class BuyerAction(BaseModel):
    session_id: str = Field(min_length=8, max_length=100)
    group_id: int | None = None  # one seller's part; none: every part still open


@public_router.post("/orders/{number}/cancel", response_model=OrderOut)
def cancel_order(number: str, payload: BuyerAction, session: SessionDep, customer: CustomerDep) -> OrderOut:
    order = _buyer_order(session, number, payload.session_id, customer)
    groups = [group for group in order.groups
              if (payload.group_id is None or group.id == payload.group_id)
              and group.status in BUYER_CANCELLABLE]
    if not groups:
        raise HTTPException(status_code=409, detail={"code": "not_cancellable",
                                                     "message": "Nothing here can be cancelled now"})
    for group in groups:
        set_status(session, group, "CANCELLED", "BUYER", "Cancelled by the buyer")
    session.commit()
    return order_out(order)


class AddressChange(BaseModel):
    session_id: str = Field(min_length=8, max_length=100)
    address: AddressIn | None = None
    preferred_date: date | None = None
    time_slot_id: int | None = None


@public_router.put("/orders/{number}/delivery", response_model=OrderOut)
def change_delivery(number: str, payload: AddressChange, session: SessionDep, customer: CustomerDep) -> OrderOut:
    """The buyer changes the address or the day, until a courier has the parts."""
    order = _buyer_order(session, number, payload.session_id, customer)
    deliveries = [group for group in order.groups if group.method == "DELIVERY"
                  and group.status not in ("CANCELLED",)]
    if not deliveries or not all(group.status in BEFORE_COURIER for group in deliveries):
        raise HTTPException(status_code=409, detail={
            "code": "too_late", "message": "A courier already has the parts; call the courier service"})
    now = datetime.now(UTC)
    if payload.address is not None:
        for key, value in payload.address.model_dump().items():
            setattr(order.address, key, value)
        order.address.updated_at = now
    if payload.preferred_date is not None:
        try:
            slot = check_schedule(session, payload.preferred_date, payload.time_slot_id)
        except FulfillmentError as error:
            raise _refuse(error) from error
    for group in deliveries:
        notes = []
        if payload.address is not None:
            notes.append("Address changed")
        if payload.preferred_date is not None:
            group.preferred_date = payload.preferred_date
            group.time_slot_id = slot.id if slot else None
            group.time_slot_label = slot_label(slot) if slot else None
            if group.delivery:
                group.delivery.confirmed_date = group.delivery.confirmed_slot = None
            notes.append(f"Day changed to {payload.preferred_date.isoformat()}"
                         + (f" {group.time_slot_label}" if group.time_slot_label else ""))
        if notes:
            _history(group, group.status, "BUYER", "; ".join(notes))
            group.updated_at = now
    session.commit()
    return order_out(order)


class RouteStopOut(BaseModel):
    group_id: int
    supplier_name: str
    location: LocationOut
    status: str
    # From the previous stop (or the buyer), in a straight line; None without coordinates.
    straight_km: float | None = None


class RouteOut(BaseModel):
    stops: list[RouteStopOut]
    google_maps_url: str | None = None
    # Places without map coordinates, listed after the others in the order given.
    unplaced: int = 0


@public_router.get("/orders/{number}/route", response_model=RouteOut)
def pickup_route(
    number: str, session: SessionDep, session_id: SessionIdQuery, customer: CustomerDep,
    lat: Annotated[float | None, Query(ge=-90, le=90)] = None,
    lng: Annotated[float | None, Query(ge=-180, le=180)] = None,
) -> RouteOut:
    """The sellers still to visit, in the order with the shortest straight-line path. The
    buyer's position, when sent, is used for this answer only and not stored."""
    order = _buyer_order(session, number, session_id, customer)
    groups = [group for group in order.groups if group.method == "PICKUP" and group.status not in TERMINAL]
    placed = [(group, _coords(group.pickup_location)) for group in groups if _coords(group.pickup_location)]
    unplaced = [group for group in groups if not _coords(group.pickup_location)]
    start = (lat, lng) if lat is not None and lng is not None else None
    ordered = [placed[index] for index in plan_route([coords for _, coords in placed], start)]
    stops, previous = [], start
    for group, coords in ordered:
        stops.append(RouteStopOut(group_id=group.id, supplier_name=group.supplier.name,
                                  location=location_out(group.pickup_location, group.supplier),
                                  status=group.status,
                                  straight_km=round(_km(previous, coords), 1) if previous else None))
        previous = coords
    stops += [RouteStopOut(group_id=group.id, supplier_name=group.supplier.name,
                           location=location_out(group.pickup_location, group.supplier),
                           status=group.status) for group in unplaced]
    destinations = [_destination(group.pickup_location, group.supplier) for group, _ in ordered]
    destinations += [value for value in (_destination(group.pickup_location, group.supplier)
                                         for group in unplaced) if value]
    url = None
    if destinations:
        params = {"api": 1, "destination": destinations[-1], "travelmode": "driving"}
        if start:
            params["origin"] = f"{start[0]:.6f},{start[1]:.6f}"
        if len(destinations) > 1:
            params["waypoints"] = "|".join(destinations[:-1])
        url = "https://www.google.com/maps/dir/?" + urlencode(params, quote_via=quote, safe=",|")
    return RouteOut(stops=stops, google_maps_url=url, unplaced=len(unplaced))


class NotificationOut(BaseModel):
    id: int
    order_number: str
    supplier_name: str | None = None
    method: str | None = None
    status: str
    created_at: datetime
    read: bool


def _my_notes(customer, session_id: str):
    if customer is None:
        return CustomerNotification.session_id == session_id
    return or_(CustomerNotification.session_id == session_id,
               CustomerNotification.order_id.in_(select(CustomerOrder.id).where(CustomerOrder.customer_id == customer.id)))


@public_router.get("/notifications", response_model=list[NotificationOut])
def my_notifications(session: SessionDep, session_id: SessionIdQuery, customer: CustomerDep) -> list[NotificationOut]:
    rows = session.execute(
        select(CustomerNotification, CustomerOrder.number, FulfillmentGroup)
        .join(CustomerOrder, CustomerOrder.id == CustomerNotification.order_id)
        .outerjoin(FulfillmentGroup, FulfillmentGroup.id == CustomerNotification.group_id)
        .where(_my_notes(customer, session_id))
        .order_by(CustomerNotification.created_at.desc(), CustomerNotification.id.desc()).limit(30)
    ).all()
    return [NotificationOut(id=note.id, order_number=number, status=note.status,
                            supplier_name=group.supplier.name if group else None,
                            method=group.method if group else None,
                            created_at=note.created_at, read=note.read_at is not None)
            for note, number, group in rows]


class SessionIn(BaseModel):
    session_id: str = Field(min_length=8, max_length=100)


@public_router.post("/notifications/read", status_code=204)
def read_notifications(payload: SessionIn, session: SessionDep, customer: CustomerDep) -> None:
    now = datetime.now(UTC)
    for note in session.scalars(select(CustomerNotification).where(
            _my_notes(customer, payload.session_id), CustomerNotification.read_at.is_(None))):
        note.read_at = now
    session.commit()


@public_router.post("/delivery/webhooks/{provider}", include_in_schema=False)
async def delivery_webhook(provider: str, request: Request, session: SessionDep) -> dict:
    """A courier service reporting a status. Every call is kept; only signed ones count."""
    body = await request.body()
    event = DeliveryWebhookEvent(provider=provider[:30], payload=body.decode("utf-8", "replace")[:20000],
                                 received_at=datetime.now(UTC))
    session.add(event)
    try:
        update = get_provider(provider).parse_webhook(
            {key.lower(): value for key, value in request.headers.items()}, body)
    except (DeliveryProviderError, NotImplementedError, ValueError, KeyError) as error:
        event.error = str(error) or type(error).__name__
        session.commit()
        raise HTTPException(status_code=401 if "signature" in event.error.lower() else 400,
                            detail="Not accepted") from error
    event.signature_valid = True
    if update.event_id:
        seen = session.scalar(select(DeliveryWebhookEvent.id).where(
            DeliveryWebhookEvent.provider == event.provider,
            DeliveryWebhookEvent.event_id == update.event_id))
        if seen is not None:
            session.rollback()
            return {"status": "duplicate"}
        event.event_id = update.event_id
    event.error = apply_provider_update(session, provider, update)
    event.processed_at = datetime.now(UTC)
    session.commit()
    return {"status": "ok" if event.error is None else "ignored"}


def apply_provider_update(session: Session, provider: str, update) -> str | None:
    delivery = session.scalar(select(Delivery).where(Delivery.provider == provider,
                                                     Delivery.external_id == update.external_id))
    if delivery is None:
        return f"No delivery {update.external_id}"
    try:
        set_status(session, delivery.group, update.status, "PROVIDER", update.note)
    except FulfillmentError as error:
        return str(error)
    return None


# ---------- Sellers: their own orders, logged in ----------

seller_router = APIRouter(prefix=f"{settings.api_prefix}/seller-portal", tags=["Seller orders"])


class SellerGroupOut(GroupOut):
    order_number: str
    created_at: datetime
    customer_name: str
    customer_phone: str | None = None
    next_statuses: list[str]


class SellerPortalOut(BaseModel):
    supplier_name: str
    locations: list[LocationOut]
    groups: list[SellerGroupOut]


def seller_group_out(group: FulfillmentGroup) -> SellerGroupOut:
    order = group.order
    allowed = sorted(TRANSITIONS.get(group.status, set()) & SELLER_STATUSES[group.method],
                     key=STATUSES[group.method].index)
    return SellerGroupOut(
        **group_out(group).model_dump(), order_number=order.number, created_at=group.created_at,
        customer_name=order.customer_name,
        # The buyer's phone goes to a seller handing the part over in person.
        customer_phone=order.phone if group.method == "PICKUP" else None,
        next_statuses=allowed,
    )


def _seller_groups(session: Session, supplier: Supplier) -> list[FulfillmentGroup]:
    return session.scalars(
        select(FulfillmentGroup).where(FulfillmentGroup.supplier_id == supplier.id)
        .options(selectinload(FulfillmentGroup.order), selectinload(FulfillmentGroup.supplier),
                 selectinload(FulfillmentGroup.pickup_location), selectinload(FulfillmentGroup.delivery),
                 selectinload(FulfillmentGroup.history),
                 selectinload(FulfillmentGroup.items).selectinload(ReservationRequest.product),
                 selectinload(FulfillmentGroup.items).selectinload(ReservationRequest.supplier_offer))
        .order_by(FulfillmentGroup.created_at.desc()).limit(100)
    ).all()


@seller_router.get("", response_model=SellerPortalOut)
def seller_portal(supplier: SellerDep, session: SessionDep) -> SellerPortalOut:
    locations = session.scalars(select(PickupLocation).where(
        PickupLocation.supplier_id == supplier.id, PickupLocation.is_active.is_(True))).all()
    return SellerPortalOut(
        supplier_name=supplier.name,
        locations=[location_out(location, supplier) for location in locations],
        groups=[seller_group_out(group) for group in _seller_groups(session, supplier)],
    )


class StatusIn(BaseModel):
    status: str = Field(max_length=30)
    note: str | None = Field(default=None, max_length=500)


@seller_router.post("/groups/{group_id}/status", response_model=SellerGroupOut)
def seller_set_status(group_id: int, payload: StatusIn, supplier: SellerDep, session: SessionDep) -> SellerGroupOut:
    group = session.get(FulfillmentGroup, group_id)
    # Another seller's order is not found, not forbidden: nothing about it leaks.
    if group is None or group.supplier_id != supplier.id:
        raise HTTPException(status_code=404, detail="Order not found")
    try:
        set_status(session, group, payload.status, "SELLER", payload.note)
    except FulfillmentError as error:
        raise _refuse(error, 409) from error
    session.commit()
    session.refresh(group)
    return seller_group_out(group)


# ---------- Staff: Admin -> Delivery ----------

admin_router = APIRouter(prefix="/api/admin/fulfillment", tags=["Delivery admin"])


class AdminGroupOut(GroupOut):
    pickup_location_id: int | None = None
    delivery_error: str | None = None
    external_id: str | None = None
    attempts: int = 0
    # The day the buyer chose is now closed (a holiday added since).
    date_unavailable: bool = False


class AdminOrderOut(BaseModel):
    number: str
    status: str
    created_at: datetime
    customer_name: str
    phone: str
    address: AddressOut | None = None
    groups: list[AdminGroupOut]


@admin_router.get("/orders", response_model=list[AdminOrderOut])
def admin_orders(
    session: SessionDep,
    method: Literal["DELIVERY", "PICKUP"] | None = None,
    status: Annotated[str | None, Query(max_length=30)] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> list[AdminOrderOut]:
    stmt = select(CustomerOrder).options(*_order_options()).order_by(CustomerOrder.created_at.desc())
    if method or status:
        groups = select(FulfillmentGroup.order_id)
        if method:
            groups = groups.where(FulfillmentGroup.method == method)
        if status:
            groups = groups.where(FulfillmentGroup.status == status)
        stmt = stmt.where(CustomerOrder.id.in_(groups))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(CustomerOrder.number.ilike(like), CustomerOrder.phone.ilike(like),
                              CustomerOrder.customer_name.ilike(like),
                              CustomerOrder.id.in_(select(FulfillmentGroup.order_id).join(Delivery)
                                                   .where(Delivery.tracking_number.ilike(like)))))
    open_days = {day for day, _ in delivery_calendar(session)}
    out = []
    for order in session.scalars(stmt.limit(limit)):
        out.append(AdminOrderOut(
            number=order.number, status=order.status, created_at=order.created_at,
            customer_name=order.customer_name, phone=order.phone,
            address=AddressOut.model_validate(order.address, from_attributes=True) if order.address else None,
            groups=[AdminGroupOut(
                **group_out(group).model_dump(), pickup_location_id=group.pickup_location_id,
                delivery_error=group.delivery.last_error if group.delivery else None,
                external_id=group.delivery.external_id if group.delivery else None,
                attempts=group.delivery.attempts if group.delivery else 0,
                date_unavailable=bool(group.preferred_date and group.status in BEFORE_COURIER
                                      and group.preferred_date not in open_days
                                      and not (group.delivery and group.delivery.confirmed_date)),
            ) for group in order.groups],
        ))
    return out


def _admin_group(session: Session, group_id: int) -> FulfillmentGroup:
    group = session.get(FulfillmentGroup, group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@admin_router.post("/groups/{group_id}/status", status_code=204)
def admin_set_status(group_id: int, payload: StatusIn, session: SessionDep) -> None:
    group = _admin_group(session, group_id)
    try:
        set_status(session, group, payload.status, "STAFF", payload.note)
    except FulfillmentError as error:
        raise _refuse(error) from error
    session.commit()


class GroupPatch(BaseModel):
    pickup_location_id: int | None = None


@admin_router.patch("/groups/{group_id}", status_code=204)
def admin_move_pickup(group_id: int, payload: GroupPatch, session: SessionDep) -> None:
    """Hand the part over at another of the seller's places."""
    group = _admin_group(session, group_id)
    if payload.pickup_location_id is not None:
        location = session.get(PickupLocation, payload.pickup_location_id)
        if location is None or location.supplier_id != group.supplier_id:
            raise HTTPException(status_code=422, detail="That place is not this seller's")
    group.pickup_location_id = payload.pickup_location_id
    _history(group, group.status, "STAFF", "Pickup place changed")
    session.commit()


@admin_router.post("/groups/{group_id}/book", status_code=204)
def admin_book(group_id: int, session: SessionDep) -> None:
    """Send a delivery to the courier service again (after it failed or was down)."""
    group = _admin_group(session, group_id)
    if group.delivery is None:
        raise HTTPException(status_code=422, detail="Not a delivery")
    group.delivery.provider = get_provider().name if not group.delivery.external_id else group.delivery.provider
    book_delivery(session, group)
    session.commit()
    if group.delivery.last_error:
        raise HTTPException(status_code=502, detail=group.delivery.last_error)


@admin_router.post("/groups/{group_id}/refresh", status_code=204)
def admin_refresh(group_id: int, session: SessionDep) -> None:
    """Ask the courier service where the delivery is now."""
    group = _admin_group(session, group_id)
    delivery = group.delivery
    if delivery is None or not delivery.external_id:
        raise HTTPException(status_code=422, detail="Not booked with a courier service yet")
    try:
        update = get_provider(delivery.provider).track(delivery.external_id)
    except (DeliveryProviderError, NotImplementedError) as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    error = apply_provider_update(session, delivery.provider, update) if update.status != group.status else None
    session.commit()
    if error:
        raise HTTPException(status_code=409, detail=error)


class LocationIn(BaseModel):
    supplier_id: int
    name: str = Field(min_length=1, max_length=200)
    address: str = Field(min_length=3, max_length=1000)
    city: str | None = Field(default=None, max_length=200)
    district: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)
    work_hours: str | None = Field(default=None, max_length=200)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    map_url: str | None = Field(default=None, max_length=500)
    instructions: str | None = Field(default=None, max_length=1000)
    is_default: bool = False
    is_active: bool = True

    @field_validator("map_url")
    @classmethod
    def web_link(cls, value: str | None) -> str | None:
        if value and not value.startswith(("https://", "http://")):
            raise ValueError("A map link starts with https://")
        return value or None


class AdminLocationOut(LocationOut):
    supplier_id: int
    is_default: bool
    is_active: bool


def _admin_location(location: PickupLocation) -> AdminLocationOut:
    return AdminLocationOut(**location_out(location, location.supplier).model_dump(),
                            supplier_id=location.supplier_id, is_default=location.is_default,
                            is_active=location.is_active)


class AdminSupplierOut(BaseModel):
    id: int
    name: str
    phone: str | None = None
    address: str | None = None
    city: str | None = None
    work_hours: str | None = None
    locations: list[AdminLocationOut]


@admin_router.get("/suppliers", response_model=list[AdminSupplierOut])
def admin_suppliers(session: SessionDep) -> list[AdminSupplierOut]:
    suppliers = session.scalars(select(Supplier).order_by(Supplier.name)).all()
    locations: dict[int, list[PickupLocation]] = {}
    for location in session.scalars(select(PickupLocation).options(selectinload(PickupLocation.supplier))
                                     .order_by(PickupLocation.is_default.desc(), PickupLocation.id)):
        locations.setdefault(location.supplier_id, []).append(location)
    return [AdminSupplierOut(
        id=supplier.id, name=supplier.name, phone=supplier.phone, address=supplier.address,
        city=supplier.city, work_hours=supplier.work_hours,
        locations=[_admin_location(location) for location in locations.get(supplier.id, [])],
    ) for supplier in suppliers]


class SupplierPatch(BaseModel):
    work_hours: str | None = Field(default=None, max_length=200)


@admin_router.patch("/suppliers/{supplier_id}", status_code=204)
def admin_supplier_hours(supplier_id: int, payload: SupplierPatch, session: SessionDep) -> None:
    supplier = session.get(Supplier, supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Seller not found")
    supplier.work_hours = payload.work_hours or None
    session.commit()


def _save_location(location: PickupLocation, payload: LocationIn, session: Session) -> None:
    for key, value in payload.model_dump().items():
        setattr(location, key, value)
    location.updated_at = datetime.now(UTC)
    if payload.is_default:
        for other in session.scalars(select(PickupLocation).where(
                PickupLocation.supplier_id == payload.supplier_id, PickupLocation.id != location.id)):
            other.is_default = False


@admin_router.post("/locations", response_model=AdminLocationOut, status_code=201)
def admin_add_location(payload: LocationIn, session: SessionDep) -> AdminLocationOut:
    if session.get(Supplier, payload.supplier_id) is None:
        raise HTTPException(status_code=422, detail="Seller not found")
    location = PickupLocation()
    session.add(location)
    _save_location(location, payload, session)
    session.commit()
    session.refresh(location)
    return _admin_location(location)


@admin_router.put("/locations/{location_id}", response_model=AdminLocationOut)
def admin_edit_location(location_id: int, payload: LocationIn, session: SessionDep) -> AdminLocationOut:
    location = session.get(PickupLocation, location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Place not found")
    if payload.supplier_id != location.supplier_id:
        raise HTTPException(status_code=422, detail="A place cannot move to another seller")
    _save_location(location, payload, session)
    session.commit()
    session.refresh(location)
    return _admin_location(location)


class SlotIn(BaseModel):
    start_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    weekdays: str = Field(default="1234567", pattern=r"^[1-7]{1,7}$")
    is_active: bool = True


class ClosedDayIn(BaseModel):
    day: date
    reason: str | None = Field(default=None, max_length=200)


class ScheduleIn(BaseModel):
    enabled: bool = True
    fee: Decimal = Field(ge=0, le=Decimal(100000000))
    currency: Literal["UZS", "USD"] = "UZS"
    min_prep_hours: int = Field(ge=0, le=336)
    days_ahead: int = Field(ge=1, le=60)
    weekdays: str = Field(pattern=r"^[1-7]{1,7}$")
    slots: list[SlotIn] = Field(default_factory=list, max_length=12)
    closed_dates: list[ClosedDayIn] = Field(default_factory=list, max_length=200)


class ScheduleOut(ScheduleIn):
    provider: str
    provider_configured: bool
    days: list[DayOut]


def _schedule_out(session: Session) -> ScheduleOut:
    config = schedule_settings(session)
    slots = session.scalars(select(DeliveryTimeSlot).order_by(DeliveryTimeSlot.sort_order,
                                                              DeliveryTimeSlot.start_time)).all()
    provider = get_provider()
    return ScheduleOut(
        enabled=config.enabled, fee=config.fee, currency=config.currency,
        min_prep_hours=config.min_prep_hours, days_ahead=config.days_ahead, weekdays=config.weekdays,
        slots=[SlotIn(start_time=slot.start_time, end_time=slot.end_time, weekdays=slot.weekdays,
                      is_active=slot.is_active) for slot in slots],
        closed_dates=[ClosedDayIn(day=row.day, reason=row.reason) for row in
                      session.scalars(select(DeliveryClosedDate).order_by(DeliveryClosedDate.day))],
        provider=provider.name, provider_configured=provider.configured,
        days=[DayOut(date=day, slots=[SlotOut(id=slot.id, label=slot_label(slot)) for slot in slots_])
              for day, slots_ in delivery_calendar(session)],
    )


@admin_router.get("/schedule", response_model=ScheduleOut)
def admin_schedule(session: SessionDep) -> ScheduleOut:
    out = _schedule_out(session)
    session.commit()
    return out


@admin_router.put("/schedule", response_model=ScheduleOut)
def admin_save_schedule(payload: ScheduleIn, session: SessionDep) -> ScheduleOut:
    for slot in payload.slots:
        if slot.start_time >= slot.end_time:
            raise HTTPException(status_code=422, detail=f"{slot.start_time}–{slot.end_time}: the window must end after it starts")
    config = schedule_settings(session)
    for key in ("enabled", "fee", "currency", "min_prep_hours", "days_ahead", "weekdays"):
        setattr(config, key, getattr(payload, key))
    config.weekdays = "".join(sorted(set(payload.weekdays)))
    config.updated_at = datetime.now(UTC)
    # Windows already chosen in orders keep their label; the rows are replaced in place.
    existing = session.scalars(select(DeliveryTimeSlot).order_by(DeliveryTimeSlot.sort_order,
                                                                 DeliveryTimeSlot.id)).all()
    by_window = {(slot.start_time, slot.end_time): slot for slot in existing}
    kept = set()
    for order, slot_in in enumerate(payload.slots, start=1):
        row = by_window.get((slot_in.start_time, slot_in.end_time))
        if row is None:
            row = DeliveryTimeSlot(start_time=slot_in.start_time, end_time=slot_in.end_time)
            session.add(row)
        row.weekdays = "".join(sorted(set(slot_in.weekdays)))
        row.is_active, row.sort_order = slot_in.is_active, order
        kept.add((slot_in.start_time, slot_in.end_time))
    for key, row in by_window.items():
        if key not in kept:
            row.is_active = False
    for row in session.scalars(select(DeliveryClosedDate)):
        session.delete(row)
    session.flush()
    for closed in {item.day: item for item in payload.closed_dates}.values():
        session.add(DeliveryClosedDate(day=closed.day, reason=closed.reason))
    session.commit()
    return _schedule_out(session)


class WebhookEventOut(BaseModel):
    id: int
    provider: str
    event_id: str | None = None
    signature_valid: bool
    received_at: datetime
    processed_at: datetime | None = None
    error: str | None = None


@admin_router.get("/webhooks", response_model=list[WebhookEventOut])
def admin_webhooks(session: SessionDep) -> list[WebhookEventOut]:
    return [WebhookEventOut.model_validate(event, from_attributes=True) for event in session.scalars(
        select(DeliveryWebhookEvent).order_by(DeliveryWebhookEvent.received_at.desc()).limit(50))]


# ---------- Pages ----------

pages_router = APIRouter(include_in_schema=False)


@pages_router.get("/admin/delivery")
def delivery_admin_page() -> FileResponse:
    return FileResponse(STATIC / "delivery-admin.html")

