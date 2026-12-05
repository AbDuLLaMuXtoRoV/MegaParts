"""Delivery providers: the courier companies that carry a seller's part to the buyer.

The order system (app/fulfillment.py) talks only to `DeliveryProvider`. Which provider runs is
the DELIVERY_PROVIDER setting:

- "mock" (default): a stand-in that books every request at once, for development, tests and
  the demo. Nothing leaves the server.
- "noor": Noor, the courier company. The adapter below is wired to its settings
  (NOOR_API_BASE_URL, NOOR_API_KEY, NOOR_API_SECRET, NOOR_WEBHOOK_SECRET) but makes no calls:
  Noor's API documentation is not in hand yet, so no endpoint, field or status name is
  guessed. Each method says what it has to do; fill them in from the documentation, map Noor's
  statuses in NOOR_STATUSES, and switch the setting. See docs/noor-integration.md.

A provider that fails, or is not configured, never loses an order: the delivery waits with
the error shown to staff, who send it again from Admin -> Delivery.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from app.config import get_settings

# The statuses the rest of the site uses for a delivery (app/fulfillment.py).
DELIVERY_STATUSES = (
    "ORDER_PLACED", "PROCESSING", "PREPARING_SHIPMENT", "READY_FOR_COURIER", "PICKED_UP",
    "IN_TRANSIT", "ARRIVING", "DELIVERED", "DELIVERY_FAILED", "CANCELLED",
)


class DeliveryProviderError(Exception):
    """The provider refused or could not be reached; the message is for staff."""


class ProviderNotConfigured(DeliveryProviderError):
    pass


@dataclass
class Place:
    name: str
    address: str
    phone: str | None = None
    latitude: Decimal | None = None
    longitude: Decimal | None = None


@dataclass
class DeliveryRequest:
    """Everything a courier company needs for one seller's part."""

    reference: str  # our id for it: order number and seller part
    recipient_name: str
    recipient_phone: str
    pickup: Place
    destination: Place
    preferred_date: date | None
    preferred_slot: str | None
    items: list[tuple[str, int]] = field(default_factory=list)  # (part, quantity)
    note: str | None = None


@dataclass
class Quote:
    fee: Decimal | None  # None: the provider prices it later
    currency: str
    estimated_date: date | None = None


@dataclass
class Booking:
    external_id: str
    tracking_number: str | None
    status: str  # one of DELIVERY_STATUSES
    confirmed_date: date | None = None
    confirmed_slot: str | None = None


@dataclass
class StatusUpdate:
    external_id: str
    status: str  # one of DELIVERY_STATUSES
    at: datetime | None = None
    note: str | None = None
    event_id: str | None = None


class DeliveryProvider:
    """What the order system needs from a courier company."""

    name = "base"

    @property
    def configured(self) -> bool:
        return True

    def quote(self, request: DeliveryRequest, base_fee: Decimal | None, currency: str) -> Quote:
        raise NotImplementedError

    def available_dates(self, destination: Place) -> list[tuple[date, list[str]]] | None:
        """Dates and time windows the provider offers, or None when it does not say: the
        site's own delivery schedule (Admin -> Delivery) is used instead."""
        return None

    def create(self, request: DeliveryRequest) -> Booking:
        raise NotImplementedError

    def track(self, external_id: str) -> StatusUpdate:
        raise NotImplementedError

    def cancel(self, external_id: str) -> None:
        raise NotImplementedError

    def parse_webhook(self, headers: dict[str, str], body: bytes) -> StatusUpdate:
        """Check the call really came from the provider, and read the status from it."""
        raise NotImplementedError


class MockProvider(DeliveryProvider):
    """Books every request at once and confirms the buyer's preferred date. `fail` makes every
    call fail, to try the error paths."""

    name = "mock"

    def __init__(self, fail: bool = False):
        self.fail = fail
        self.bookings: dict[str, str] = {}

    def _check(self) -> None:
        if self.fail:
            raise DeliveryProviderError("Mock provider set to fail")

    def quote(self, request, base_fee, currency):
        self._check()
        return Quote(fee=base_fee, currency=currency, estimated_date=request.preferred_date)

    def create(self, request):
        self._check()
        external_id = f"MOCK-{request.reference}"
        return Booking(
            external_id=external_id,
            tracking_number=f"MK{secrets.randbelow(10**8):08d}",
            status="ORDER_PLACED",
            confirmed_date=request.preferred_date,
            confirmed_slot=request.preferred_slot,
        )

    def track(self, external_id):
        self._check()
        return StatusUpdate(external_id=external_id, status=self.bookings.get(external_id, "ORDER_PLACED"))

    def cancel(self, external_id):
        self._check()
        self.bookings[external_id] = "CANCELLED"

    def parse_webhook(self, headers, body):
        secret = get_settings().mock_webhook_secret.encode()
        expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, headers.get("x-signature", "")):
            raise DeliveryProviderError("Bad signature")
        data = json.loads(body)
        if data.get("status") not in DELIVERY_STATUSES:
            raise DeliveryProviderError(f"Unknown status {data.get('status')!r}")
        at = data.get("at")
        return StatusUpdate(
            external_id=str(data["external_id"]), status=data["status"],
            at=datetime.fromisoformat(at) if at else None, note=data.get("note"),
            event_id=data.get("event_id"),
        )


# Noor's own status names -> ours. Filled in from Noor's documentation; until then empty, and
# a status not listed here is kept for staff and never guessed.
NOOR_STATUSES: dict[str, str] = {}


class NoorProvider(DeliveryProvider):
    """Noor courier service. Every method is a placeholder until Noor's API documentation and
    keys arrive; none of them calls anything."""

    name = "noor"

    def __init__(self):
        settings = get_settings()
        self.base_url = settings.noor_api_base_url.rstrip("/")
        self.api_key = settings.noor_api_key
        self.api_secret = settings.noor_api_secret
        self.webhook_secret = settings.noor_webhook_secret

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.api_key)

    def _pending(self, operation: str) -> DeliveryProviderError:
        if not self.configured:
            return ProviderNotConfigured("Noor is not configured: set NOOR_API_BASE_URL and NOOR_API_KEY")
        return DeliveryProviderError(
            f"Noor {operation}: waiting for Noor's API documentation (app/delivery_providers.py)"
        )

    def quote(self, request, base_fee, currency):
        # Noor's price for the route, if its API gives one; else the site's own fee.
        raise self._pending("price calculation")

    def available_dates(self, destination):
        # Noor's delivery days and windows, if its API offers them. None: the site's schedule.
        return None

    def create(self, request):
        # Send recipient, pickup place, destination, preferred date and window, and items;
        # return Noor's id, tracking number, status and any confirmed date.
        raise self._pending("create delivery")

    def track(self, external_id):
        raise self._pending("tracking")

    def cancel(self, external_id):
        raise self._pending("cancel")

    def parse_webhook(self, headers, body):
        # Verify the signature with NOOR_WEBHOOK_SECRET the way Noor documents it, then read
        # the delivery id and status (mapped through NOOR_STATUSES).
        raise self._pending("webhook")


_PROVIDERS = {"mock": MockProvider, "noor": NoorProvider}
_override: DeliveryProvider | None = None


def get_provider(name: str | None = None) -> DeliveryProvider:
    if _override is not None and name in (None, _override.name):
        return _override
    key = (name or get_settings().delivery_provider or "mock").lower()
    if key not in _PROVIDERS:
        raise DeliveryProviderError(f"Unknown delivery provider {key!r}")
    return _PROVIDERS[key]()


def use_provider(provider: DeliveryProvider | None) -> None:
    """Tests: run every call through this provider (None goes back to the setting)."""
    global _override
    _override = provider
