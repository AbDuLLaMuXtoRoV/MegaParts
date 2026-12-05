# Connecting Noor (delivery)

Delivery runs today on a **mock** courier service: every delivery is booked at once, gets a
test tracking number (`MK…`) and the customer's preferred day is taken as confirmed. Nothing
leaves the server. Everything else (checkout, tracking, seller links, admin, webhooks) is
real and does not change when Noor is connected.

## What is waiting for Noor

Noor's API documentation and keys are not in hand, so no Noor endpoint, field or status name
has been guessed. `NoorProvider` in `app/delivery_providers.py` has one method per operation,
each raising "waiting for Noor's API documentation" until it is written:

| Method | What it must do | Used when |
|---|---|---|
| `quote(request, base_fee, currency)` | Noor's price for this pickup → address; return `Quote(fee, currency, estimated_date)`. Return the site's own `base_fee` if Noor does not price per request. | Booking each seller's part |
| `available_dates(destination)` | Noor's delivery days and time windows, if its API offers them. Leave `None` to keep using the schedule in Admin → Delivery. | Checkout calendar (future) |
| `create(request)` | Create the delivery: recipient, phone, pickup place (seller), destination, preferred day and window, items, courier note. Return `Booking(external_id, tracking_number, status, confirmed_date, confirmed_slot)`. Set `confirmed_date` only if Noor confirms a day. | Right after checkout, and "Send to courier service" in admin |
| `track(external_id)` | Current status → `StatusUpdate(external_id, status)`. | "Refresh tracking" in admin |
| `cancel(external_id)` | Cancel at Noor. | Buyer or staff cancels a delivery before pickup |
| `parse_webhook(headers, body)` | Verify Noor's signature with `NOOR_WEBHOOK_SECRET` exactly as Noor documents it; read the delivery id, status and event id. Raise `DeliveryProviderError("Bad signature")` when it does not verify. | `POST /api/v1/delivery/webhooks/noor` |

`DeliveryRequest` carries everything Noor is likely to need (see the dataclass). If Noor needs
more (for example the courier note in a separate field, parcel size or weight), add it there.

### Statuses

The site uses these delivery statuses everywhere: `ORDER_PLACED`, `PROCESSING`,
`PREPARING_SHIPMENT`, `READY_FOR_COURIER`, `PICKED_UP`, `IN_TRANSIT`, `ARRIVING`, `DELIVERED`,
`DELIVERY_FAILED`, `CANCELLED`. Map Noor's own names onto them in `NOOR_STATUSES`; a status
not listed there is not applied (it is kept in the webhook log for staff). Noor may report a
later step without the ones before it; the site accepts that.

## Switching on

In `.env` (never in the browser or the repository):

```bash
DELIVERY_PROVIDER=noor
NOOR_API_BASE_URL=https://…        # from Noor
NOOR_API_KEY=…
NOOR_API_SECRET=…
NOOR_WEBHOOK_SECRET=…
```

Give Noor the webhook address `https://<your domain>/api/v1/delivery/webhooks/noor`. Restart
the site. Admin → Delivery shows which service is active.

Deliveries booked with the mock before the switch keep `provider = mock`; they can be finished
by hand in Admin → Delivery.

## When Noor is down

A delivery that Noor refuses or cannot receive is not lost: the order is saved first, the
error is shown on the delivery in Admin → Delivery ("Courier service: …"), and staff press
"Send to courier service" to try again. Customers see "Sending the request to the courier
service" until it is booked.

## Testing the webhook path today

The mock signs with `MOCK_WEBHOOK_SECRET` (HMAC-SHA256 of the body, hex, in `X-Signature`):

```bash
body='{"event_id":"evt-1","external_id":"MOCK-MP-000001-1","status":"PICKED_UP"}'
sig=$(printf %s "$body" | openssl dgst -sha256 -hmac "mock-webhook-secret" | cut -d' ' -f2)
curl -X POST localhost:8000/api/v1/delivery/webhooks/mock -H "X-Signature: $sig" -d "$body"
```
