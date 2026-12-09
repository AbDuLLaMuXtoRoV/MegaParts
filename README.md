# MegaParts catalog backend

PostgreSQL + FastAPI backend for the audited auto-parts workbook. It keeps brands and
suppliers separate, models all catalog many-to-many relationships, and quarantines master
products whose cross-supplier audit status is `CONFLICT`.

## Run locally

```bash
cp .env.example .env
docker compose up -d postgres
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
alembic upgrade head
catalog-import 'IRIZON_Master_Catalog_v2.0 (1).xlsx'
uvicorn app.main:app --reload
```

The active master source is `IRIZON_Master_Catalog_v2.0 (1).xlsx`. Catalog workbooks are
private business data and are not in this repository; put the workbook in the project folder
before importing (the workbook-based tests skip without it). Re-import atomically
with `catalog-import <workbook> --replace`. The importer auto-detects the IRIZON v2 schema
while retaining compatibility with the original audited workbook. Without `--replace`, the
command refuses to modify a populated catalog.

Search examples:

```bash
curl --get 'http://localhost:8000/api/v1/search' --data-urlencode 'q=PT 43'
curl --get 'http://localhost:8000/api/v1/search' --data-urlencode 'q=94544449'
curl --get 'http://localhost:8000/api/v1/search' --data-urlencode 'q=Nexia 3 amortizator'
curl --get 'http://localhost:8000/api/v1/search' --data-urlencode 'q=Cobalt ABS oldi LH'
curl --get 'http://localhost:8000/api/v1/search' --data-urlencode 'q=Spark benzin nasos'
```

`oldi`, `orqa`, `LH`, `RH`, `передний`, and `задний` are normalized to canonical
position/side terms. Code normalization ignores spacing and punctuation, so `PT43` and
`PT 43` are equivalent.

Search parses product, vehicle, brand, reference, position, and side as independent intents.
The configurable vocabulary lives in `app/search_vocabulary.py`; it expands Cyrillic,
Latin/transliterated product names and common vehicle aliases without rewriting catalog data.
Every catalog model name (for example `nexia` → Daewoo Nexia) is also recognized as a
vehicle automatically; models shorter than four characters (`K5`, `X70`) are skipped as too
ambiguous.

### Typo tolerance

Customers find parts even when they misspell them. Before any correction, search already
accepts:

- Uzbek apostrophes in any form or none (`yoqilgi`, `yoqilgʻi`, `yoqilg'i`), and `ё` as `е`.
- Words in any order (`масляный фильтр` finds "Фильтр масляный").
- Part-type names in all three languages (`шрус`, `катушка зажигания`).
- Filler words in a sentence (`Cobalt uchun svecha kerak`, `нужны колодки для кобальт`).
  The list is `STOP_WORDS` in `app/search_vocabulary.py`.

When a query word is not a catalog word or prefix, `app/vocabulary.py` corrects it:

- **Typos:** 1 edit for words up to 5 letters, 2 for longer; transpositions count as one
  (`amortizatr`, `brake pda`).
- **Spelling by ear:** words that sound alike: Uzbek h/x and q/k, transliteration, unstressed
  о/а and е/и, voiced/voiceless pairs (`neksiya` → `nexia`, `kalotki` → `kolodka`,
  `амартизатор`).
- **Misspelled start of a longer word:** `salnek` → `salnigi`.
- **Words run together:** `moyfiltri` → `moy filtri`.
- **Wrong keyboard layout:** `cdtxf` → `свеча`, `лщдщвлф` → `kolodka`.

Each word keeps a few likely fixes, and search tries the resulting queries in order. It
keeps the first one that finds parts, so a plausible but useless fix gives way to the next.
Only if no fix finds anything are words the catalog has never seen left out
(`kolodka brembo` → `kolodka`).

A correction is used only when the original spelling found no exact or compatible match.
The response then carries `corrected_query`, and the page shows what was searched. Words with
digits and words under three letters are never corrected. Pass `spellcheck=false` to search
the literal spelling; the page offers this as "Search for exactly that". Analytics record what
the customer typed, not the correction.

`GET /api/v1/suggest?q=` powers the list under the search box. It returns the spelling fix,
matching part types with counts, and top parts, and accepts the same car parameters as search.
Suggestions are not recorded in analytics.

### Search by car

`GET /api/v1/vehicles` lists cars that have at least one searchable fitted part. Search accepts
`make`, `make` + `model`, or `vehicle_id` (one generation), and `q` may be empty to list every
part for that car:

```bash
curl --get 'http://localhost:8000/api/v1/search' --data-urlencode 'make=Chevrolet' --data-urlencode 'model=Cobalt'
curl --get 'http://localhost:8000/api/v1/search' --data-urlencode 'q=svecha' --data-urlencode 'make=Chevrolet' --data-urlencode 'model=Cobalt'
```

A vehicle typed into `q` overrides the selected car. The catalog page remembers the chosen car
per browser.

### Browse by part type

The catalog page lets customers pick their car, then a part group (Engine, Brakes,
Suspension, …) and a part type, or type a search and narrow the results by part type. It is
available in Uzbek, Russian and English and has a larger-text switch.

`GET /api/v1/part-groups` lists every group with its part types and searchable part counts;
pass `make`/`model`/`vehicle_id` to count only parts that fit that car. Search accepts
`category` (a group or a type) and allows an empty `q` with it:

```bash
curl --get 'http://localhost:8000/api/v1/search' --data-urlencode 'category=CAT-BRK' --data-urlencode 'make=Chevrolet'
```

Search responses include `category_counts` (matches per part type). Parts marked `universal`
(chemicals, tools, bulbs) count as fitting every car when a car is chosen.

The workbook's Categories sheet stays the source of truth. `app/part_types.py` adds the
standard mechanical part types the workbook does not define yet (brake discs, clutch kit,
timing belt, …) so customers can browse the whole car; the importer and migration
`20261021_0008` add only the missing ones and never overwrite workbook rows. Add products
to these types from `/admin/catalog`.

### Admin search vocabulary

`/admin/search-analytics` has a “Teach search a new word” panel and a Fix button on zero-result
queries. An alias maps a customer word to a part concept or a car; the target must already
exist in the vocabulary or the catalog. Aliases take effect on the next search.

- `GET /api/admin/search-aliases`, `POST /api/admin/search-aliases`,
  `DELETE /api/admin/search-aliases/{id}`
- `GET /api/admin/search-aliases/targets` (suggested part concepts and cars)

Set `SEARCH_DEBUG=true` only in development to include parsed intent and per-result score
components in API responses. Production responses omit `search_debug`.

## Data integrity decisions

- `SUPPLIER_INTERNAL_CODE` rows are deliberately excluded from `reference_numbers`.
  They remain searchable through `supplier_offers.supplier_sku` and are retained verbatim
  in `raw_supplier_products`.
- Every source row is retained in `raw_supplier_products` with audit status/reason and its
  source payload.
- Products marked `CONFLICT` remain linked for investigation but have
  `products.is_searchable = false`; the public search API never returns them.
- The API exposes catalog search only. Checkout, payment, and delivery are outside scope.

OpenAPI documentation is available at `http://localhost:8000/docs`.

## Full workbook import

`catalog-import` loads every data sheet of the IRIZON v2 workbook: brands, categories and
category attributes, products (uz/ru/en names, specs, EAN, status), product attributes,
references, vehicles (years, engine, body, fuel, power…), fitments (position, side, quantity,
confidence…), suppliers, supplier offers, search synonyms, supersessions, kits, media, the
review queue, cross-supplier audit findings (the Merge Conflicts sheet is its CONFLICT subset),
settings, the Lists sheet (form dropdowns), and the Data Dictionary (form help text).
Spreadsheet formula columns (`AVTO (formula)` in the Data Dictionary) are recomputed, not
stored. Search synonyms feed search, so Cyrillic vehicle names such as `Тико` or `Кобальт`
are recognized.

## IRIZON profile (catalog editor)

After signing in, `/admin/catalog` shows the supplier profile and the full catalog. Every
product opens as a form with all workbook fields, category-specific attributes, reference
numbers, vehicle fitments, and supplier offers. Saving validates against the workbook's Lists,
updates search immediately, and refuses stale edits (`409`) when the product changed after it
was opened. Prices or stock typed into an offer mark it `LIVE`; removing an offer deactivates it
so reservations keep working. Status other than `ACTIVE` hides a product from search.

## Admin login

Every `/admin/*` page and `/api/admin/*` endpoint requires signing in at `/admin/login`.
Signed-out pages redirect to the login form and APIs return `401`. Configure the account in
`.env`:

```bash
ADMIN_USERNAME=irizon
ADMIN_PASSWORD=<long random password>
SESSION_SECRET=<long random string>   # keeps admins signed in across restarts
SECURE_COOKIES=true                   # when served over HTTPS
```

Admin stays locked until `ADMIN_PASSWORD` is set. Sessions last 12 hours
(`ADMIN_SESSION_HOURS`) in an HttpOnly, SameSite=Lax cookie; changing the password signs
everyone out. Five failed logins from one address lock that address out for 15 minutes.
Restart the server after editing `.env`.

## Pilot mode and search analytics

Set `PILOT_MODE=true` to record search quality events, show the post-click Uzbek feedback
controls, and enable the admin dashboard:

```bash
PILOT_MODE=true uvicorn app.main:app --port 8001
```

The dashboard is available at `http://localhost:8001/admin/search-analytics`. It includes
today, 7-day, 30-day, and custom date ranges. “Needs Catalog Work” flags zero-result
queries, negative feedback, repeated searches without a product click, and queries averaging
at least 50 results without a click.

Pilot endpoints:

- `POST /api/search-events`
- `POST /api/search-events/{id}/click`
- `POST /api/search-events/{id}/action`
- `POST /api/search-events/{id}/feedback`
- `GET /api/admin/search-analytics`

When pilot mode is disabled, search behavior is unchanged, events are not written, feedback
is hidden, and pilot/admin endpoints return `404`.

## Supplier offers v1

Product search and detail responses contain freshness-ranked `offers`. Ranking follows the
product blueprint: available stock, then fresh data, configured preferred suppliers, lower
price, and then the seller's reliability and the quickest hand-over.
Configure freshness with `OFFER_FRESH_HOURS` / `OFFER_RECENT_HOURS` and preferred supplier
IDs with `PREFERRED_SUPPLIER_IDS=1,2`.

- Supplier pages: `/suppliers/{supplier_id}`
- Supplier admin and XLSX upload: `/admin/suppliers`
- Import history: `/admin/supplier-imports`
- Reservation request: `POST /api/v1/reservations`

Supplier XLSX files must include a `supplier_sku` (or `sku`, `supplier code`, `article`,
`code`) column. Price, stock, warehouse, currency, brand, and reference are optional.
Confirmed supplier-SKU mappings and exact brand/reference matches can update or create an
offer. Unmatched rows are retained in the review queue and never create Master Products.
Existing catalog prices and stock are labeled `DEMO`; imported supplier availability is
labeled `LIVE`. Reservations are lightweight contact requests only—there is no checkout,
payment, or delivery workflow.

Optional offer-label columns (English, Uzbek or Russian headers and values):

- `origin` / `turi`: genuine, OE, analog or budget.
- `condition` / `holati`: new, used or remanufactured.
- `warranty` / `kafolat`: months.
- `returns` / `qaytarish`: days.
- `lead time` / `muddat`: days; 0 means in stock now.

Unknown values are left blank rather than rejected. Price lists are shown as possibly
outdated after `OFFER_OUTDATED_DAYS` (7) and hidden after `OFFER_HIDDEN_DAYS` (14).

## Fit confidence and seller trust

These features were adopted from leading parts sites (RockAuto, eBay, Emex, ZZap, Exzap):

- **Fit verdict:** every result and part page says "fits your car", "check this condition",
  "only some generations" or "not for your car". It explains why, using the listed
  generation, position and fitment condition notes.
- **Ask the seller:** a Telegram message prefilled with the part, its numbers, the car and
  the VIN.
- **Garage:** up to five saved cars with an optional VIN. Uzbek-built `XWB` VINs are
  recognized. The most common models are offered as one-tap tiles.
- **Reservations:** they carry the car, VIN and a note. Buyers follow the status under
  *My reservations* (`GET /api/v1/reservations?session_id=`). Staff move each reservation
  through REQUESTED → CONFIRMED → READY → COMPLETED/CANCELLED at `/admin/requests`.
- **Supplier reliability:** the share of finished reservations a supplier honoured over 90
  days. A buyer's no-show does not count. It is shown to buyers after 5 outcomes.
- **Verified sellers:** staff enter the legal name, INN, licence, address/market row, hours
  and a map link at `/admin/suppliers`. Ticking "verified" requires the legal name and INN.
- **Alternatives:** the same part number from another brand, other options of the same
  part type for the car, and parts usually replaced together (`COMPLETE_THE_JOB` in
  `app/part_types.py`).
- **Part requests:** a search that finds nothing offers a request form
  (`POST /api/v1/part-requests`).
- **Fit reports:** buyers answer "did it fit?" (`POST /api/v1/products/{id}/fit-reports`).
  Repeated "did not fit" reports warn buyers and are listed for staff at `/admin/requests`.
- **Popularity:** parts reserved 3 or more times in 90 days are marked "often reserved".
- **Part pages:** every part has its own address, `/part/{id}`, with a title, description,
  schema.org `Product` data (`mpn`, `isAccessoryOrSparePartFor`, offers) and a plain-HTML
  summary. Search engines find them through `/sitemap.xml` and `/robots.txt`.
- **Search names:** Uzbek typed in Cyrillic matches the Latin-script catalog, and Ravon
  names (R4, R2, Nexia R3) find the matching Chevrolets.

## Sellers' price lists

Sellers send their own Excel exports (`.xlsx` or `.xls`) in any layout. Staff add the seller
and upload the list at `/admin/suppliers` ("Upload price list"), or from the command line:

```bash
python -m app.price_list_import --supplier "BOS-KOS" "BOS-KOS SECO_UZ.xlsx"
```

- `app/price_list_reader.py` finds the name, model, brand, unit, country, code and price
  columns by their titles (`Наименование`, `Модел`, `BREND`, `NARXI`, …) or, where a column
  has no title, by what it holds. Headings between rows give the warranty
  (`GARANTIYA 10.000 KM 3 OY`), a status column gives the seller's label (`YANGI KELDI`,
  `-20% AKSIYA`), and phone numbers above the table fill in the seller's contacts. A list
  whose prices stay under 10,000 is read as US dollars.
- `app/part_names.py` reads the seller's slang (`KALODKA OLDI`, `amartizator`, `GALOVKA`)
  into a part type, position, side, repair size and part numbers, and writes the part's
  name in Uzbek, Russian and English. The seller's wording stays searchable.
- `app/price_list_import.py` adds each row as a catalog part fitted to the cars named
  (`NEXIA(CIELO)`, `TICO/DAMAS`, `LACETTI 1,6`; missing cars are added), with the seller's
  offer. A new list from a seller replaces their previous one. After improving the name
  rules, `rename_price_list_parts()` rewrites existing names from the sellers' wording.
- Matching follows the blueprint's rules. Sellers' parts are joined only on the same brand
  and the same carmaker number (`OE`) or part maker's article (`AFTERMARKET`), and only when
  the variant does not conflict: front/rear, left/right, repair size (STD, 0.25) and
  inner/outer are part of a part's identity; a missing one is not a conflict. A seller's own
  code is kept as `SUPPLIER_SKU` and never joins parts. Parts without a number are never
  joined across sellers on a similar name: the catalog team gets a review item instead
  (`/admin/catalog`, "Open review items"), as for article collisions and unrecognised names.
  Parts several sellers offer get a cross-supplier audit (CONFIRMED or PROBABLE).
- Position, side, repair size, placement, gearbox and engine type are stored as part
  attributes and shown on the part page. Raw rows keep the import batch and match status.
- Lists that name parts without price or stock never expire; priced lists follow
  `OFFER_OUTDATED_DAYS` / `OFFER_HIDDEN_DAYS`.
- A column titled `OEM` (`OEM kod`, `Оригинальный номер`, `Каталожный номер`, …) is always
  saved as the part's OEM code, whatever the number looks like.

## OEM codes

Every part page, result card and the table view show the part's OEM code (the carmaker's
number: references of type `OE` or `OES`), or say it is not known yet.

- **Staff** fill in missing codes at `/admin/oem` (`app/oem.py`): coverage by seller, the
  parts without a code (filter by seller or text), one box per part, and an Excel round
  trip (`GET /api/admin/oem/missing.xlsx`, fill in the `OEM code` column, upload at
  `POST /api/admin/oem/upload`). Staff codes are saved as `OE`, `MANUAL`, `HIGH`, verified,
  and can be removed again if mistyped. `96267421/22` counts as two codes.
- **Hints:** the same kind of part, for a shared car, with a similar name and no conflicting
  position/side/size, from another seller, offers its OEM code as "possible". It is never
  copied automatically (blueprint: weak matches are suggestions only).
- **Buyers and mechanics** can send a code from a part page that has none
  (`POST /api/v1/products/{id}/oem-suggestions`). It is shown only after staff accept it.

### OEM check against a parts catalogue file

`app/oem_reference.py` checks sellers' OEM codes against a parts catalogue file collected
from AUTODOC (sheet `Parts`: part type, brand, article, the GM/Daewoo/Ravon OE codes and the
engine versions each part fits). AUTODOC states its data comes from TecAlliance, so the file
is not in the repository. Load it, which replaces the previous file and checks the parts
already listed:

```bash
python -m app.oem_reference load chevrolet_uzbekistan_parts_catalogue_lastt.xlsx
python -m app.oem_reference check --dry-run   # check again, report only
```

What collecting left around a code is dropped ("SGM) (95025848", "96 273 708 (10x)"), and
Chevrolet/Daewoo codes the collector put in the other makes' column (a stray bracket in
autodoc's maker label: "BUICK SGM), CHEVROLET, DAEWOO (96561754") are read as well.

Every price-list row with an OE code is then compared with the file's part types for that
code (the file's 1,000 types are read into our categories; kits are never compared):

- **Confirmed** (same kind of part): the code is marked checked (`verified`, `AUTODOC`), and
  the part gets the file's analog numbers (other brands' articles, `AFTERMARKET` with their
  brand, so search finds the part by them; folded on the part page) and its cars. A car
  needs half of the file's matching parts, and at least two, to list it. Only engine
  versions sold here are read as our cars (`ENGINE_CARS`).
- **Wrong** (the file gives the code to another kind of part): a new part is saved as
  `DRAFT`, hidden from buyers, with a review note in the catalog editor; staff fix it and
  set it `ACTIVE`. A part already on the site keeps showing and gets the note.
- **Not in the file:** nothing changes.

A buyer who searches for a code the file knows but no part on the site has (whatever car or
part type is chosen) is told what the part is (our part type, the file's name for it, the
cars it fits) and that we do not have it yet (`catalogue_part` in the search answer).

### OEM corrections file

`app/oem_corrections.py` applies a file of sellers' rows whose OEM codes were checked on
autodoc.parts (sheet `All parts`: the seller's file and row, the seller's code, the correct
code and how it was found). Rows are matched to parts by the seller's row and part name; if
more than 5% do not match (the lists were uploaded again since), nothing is changed.

```bash
python -m app.oem_corrections Ehtiyot_qismlar_OEM_tuzatilgan_v3.xlsx --dry-run   # report only
python -m app.oem_corrections Ehtiyot_qismlar_OEM_tuzatilgan_v3.xlsx
```

- Codes autodoc confirmed, fixed codes and codes found through the seller's article are
  added; they are marked checked only when the parts catalogue file or autodoc's part type
  agrees with ours. A disagreement leaves a review note instead.
- A wrong seller code is removed from that part (a note says what it is and the right
  code); a typo of the right code (a lost leading 0) stays as the seller's code.
- Codes found only by car model go to Admin → OEM codes as suggestions for staff.
- A part merged from different parts' rows gets no codes, only a note to split it.

Running the same file again changes nothing.

## VIN decoder

Built in layers, following the VIN decoder plan; see `docs/vin-decoder.md`. Layer 1 (VIN rules,
`app/vin.py`) checks every VIN customers type: format, check digit, maker and country from the
first three characters (NHTSA vPIC's list plus codes it lacks, in `app/data/`), and model year
where it can be trusted. Every attempt is saved in `vin_lookups`. Layer 2 (`app/vin_cars.py`)
shows the model and engine for free: from our cache, NHTSA vPIC for US-market cars, or VIN
patterns customers teach by answering "Is this your car?". Layer 3 (`app/vin_paid.py`) gets the
exact build from 17vin when a customer asks for it, paid once per car and kept; it is off until
`VIN17_USER` and `VIN17_PASSWORD` are set. Staff follow all of it on `/admin/vin`. Layer 5
(`app/crossref.py`, `/admin/crossref`) leads from a part number to every seller's part for it:
the same number, newer numbers and equivalents, at most two links deep, labelled Original /
Original, newer number / Equivalent (brand). Layer 6 (`/admin/part-names`) gives each part type
an Uzbek Cyrillic name next to the Latin, Russian and English ones, for a native speaker to
review, plus the search words customers type.

## Buying across sellers

- **Offer order:** in stock first, then fresh lists, preferred suppliers, price, then the
  seller's reliability and the quickest hand-over. Buyers can mark favourite sellers, which
  come first for them.
- **Quality grades:** every part is graded ORIGINAL (carmaker), KOREA (Korean-made or OE
  supplier), CHINA, BUDGET or OTHER. Search filters by grade and brand and can sort by price
  (`quality`, `brand`, `sort=price` on `/api/v1/search`). A part page offers the same part
  number from other brands as best / value / budget choices.
- **Basket:** parts from several sellers reserved at once
  (`POST /api/v1/reservations/basket`); each seller gets their own reservations, sharing a
  basket id, and a ready Telegram message. A basket can be shared as a link.
- **Ready repair lists:** `GET /api/v1/jobs` (front brakes, oil change, timing, clutch, …,
  `JOBS` in `app/part_types.py`) picks the part for each step for the buyer's car.
- **Sellers directory** (`GET /api/v1/sellers`) and a **"Sell on MegaParts"** form
  (`POST /api/v1/seller-applications`, listed for staff at `/admin/requests`).
- The home page has a FAQ with schema.org `FAQPage`, `Organization` and `WebSite` data.

## Delivery and self-pickup

`app/fulfillment.py`. At checkout the buyer chooses, for the whole basket or seller by seller,
**delivery** (a courier brings it) or **pickup** (they collect it from each seller). The
basket becomes an order (`MP-000123`) split into one part per seller, each with its own
status and history, so one seller can be ready while another is still preparing. An order is
complete only when every part is delivered, collected or cancelled.

- **Delivery:** name, phone, address (region, district, street, building, apartment,
  landmark), a day from a calendar and a time window, a note for the courier. Days come from
  the schedule in Admin → Delivery: preparation time, courier days, time windows, closed days
  and holidays. The day is the buyer's wish until the courier service confirms it. Courier
  services sit behind `app/delivery_providers.py`; today a mock books instantly, and Noor is
  wired but waits for its API documentation (`docs/noor-integration.md`). A delivery the
  service refuses or cannot receive keeps the order and is sent again from admin.
- **Pickup:** each seller's place (sellers may have several: `pickup_locations`), its hours,
  phone and directions; a map (Leaflet + OpenStreetMap) of the places still to visit with the
  shortest visiting order (straight-line distances, shown as such) and one link that opens the
  whole route in Google Maps. A seller with no place set up shows its own address.
- **Tracking:** `/?view=order&number=…` shows every seller's part with a progress bar, its
  items, place or delivery details and history; buyers can cancel a part until it has left
  the seller and change the address or day until a courier has it. Status changes appear as
  updates in "My orders" (a badge on the button), and in the bot for buyers with Telegram
  (`NOTIFIERS`; an SMS or e-mail sender goes there too).
- **Sellers** get a private link (`/seller/{token}`, no account; issued in admin, a new one
  stops the old) listing only their own parts, where they mark ready, delayed or collected.
- **Staff** (`/admin/delivery`): every order by seller part, filtered by method, status or
  search; any status can be set to correct one; deliveries resent or their tracking refreshed;
  the delivery schedule and fee; sellers' pickup places, hours and links; the log of calls
  from the courier service (`POST /api/v1/delivery/webhooks/{provider}`, signed).
- The reservations in a part follow it (ready, completed, cancelled), so seller reliability
  and the staff requests page stay right.

## Customer accounts

`app/accounts.py`. Buyers sign up and log in with their phone number (+998…) and a password
(at least 8 characters, stored as a scrypt hash). The login is a signed HttpOnly cookie
(`megaparts_customer`, 30 days, signed with `SESSION_SECRET`). An account keeps:

- **orders and reservations on every device**: what a browser ordered before logging in moves
  into the account at the first login there; logged in, a phone sees the computer's orders;
- **name, phone and delivery addresses**, filled in at checkout ("save this address");
- **cars and favourite sellers**, synced between devices (`PUT /api/v1/account/preferences`);
- a **profile page** (`/?view=account`): details, addresses, cars, favourites, password,
  log out, log out on all devices (and a password change ends every other login).

Wrong passwords are throttled per phone and per address. Phones are not confirmed yet:
`phone_verified` and `app/sms.py` wait for an SMS service (e.g. Eskiz.uz). Until then staff
reset a forgotten password in **Admin → Customers** (`/admin/customers`), which shows a
one-time temporary password and ends the buyer's logins.

### Log in with Telegram

`app/telegram_login.py`. "Telegram orqali kirish" opens the site's bot; the buyer presses
Start, the first time shares their phone with Telegram's button (so the phone is confirmed,
and an account with that phone, made with a password, gets Telegram linked instead of a
second account), and types the 6-digit code the bot sends on the site. The code typed back
is what stops a login link sent by someone else from logging anyone in; codes are hashed,
last 10 minutes, and five wrong ones end the login.

Make a bot in @BotFather and set, in `.env`:

```bash
TELEGRAM_BOT_TOKEN=123456:ABC…      # from @BotFather; stays on the server
TELEGRAM_BOT_USERNAME=MegaPartsBot  # without the @
```

The server reads the bot's messages itself (long polling), so it works on any address,
the demo's changing links included; one server process should run it. Without the token the
button is hidden.

### The cabinet inside Telegram

`app/tg_app.py`, `app/static/tg.html`. The bot's menu button ("Kabinet") and its messages open
`/tg`, a Telegram Mini App: the buyer's active and finished orders, each seller's part with
its status, items, place, directions, call and message buttons, cancelling, the route across
sellers; their profile (name, confirmed phone, addresses, cars, favourite sellers), order
news on or off, language (uz, ru, en), and help. Search and the catalog open the site in the
same window, already signed in.

- **Who it is:** Telegram signs the data it gives the app with the bot's token; the page sends
  it in the `X-Telegram-Init-Data` header and the server checks it (`app/tg_webapp.py`, valid
  for a day). The site's own endpoints then answer for the account with that Telegram.
- **First time:** the app asks Telegram for the phone; the bot links it to the account with
  that phone (signed up on the site) or makes one. Older Telegram apps get the bot's
  share-phone button in the chat instead.
- **Order news:** each status change, and a new order, is sent to the bot after it is saved,
  in the background, with a button that opens the order. Buyers switch it off in the app.
- **Address:** `PUBLIC_URL` is the site's https address for those buttons (Telegram opens
  apps over https only). Render's own address is used there; `start-demo.ps1` sets the
  tunnel's link and restarts the website when the link changes. The menu button is set
  when the server starts.

## Public demo (Render + Neon)

The demo runs on Render's free web service with a free Neon Postgres database (Render's own
free database is deleted after 30 days; Neon's does not expire).

1. Create a Neon project in AWS Europe (Frankfurt) and copy its connection string.
2. Load the catalog into it from a machine that has the workbook:

   ```bash
   DATABASE_URL='<neon connection string>' alembic upgrade head
   DATABASE_URL='<neon connection string>' catalog-import 'IRIZON_Master_Catalog_v2.0 (1).xlsx'
   ```

3. In Render, choose New > Blueprint, pick this repository, and enter `DATABASE_URL` and
   `ADMIN_PASSWORD` when asked. `render.yaml` sets up the rest.

Free Render services sleep after 15 idle minutes, so the first visit after a pause takes
about a minute. `postgresql://` connection strings are accepted as-is.

## Test

```bash
pytest
```
