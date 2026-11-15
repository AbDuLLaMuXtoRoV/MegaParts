# VIN decoder

Follows *MegaParts VIN Decoder Plan* (8 November 2026). Layers are built one at a time.

| Layer | Status |
|---|---|
| 1. VIN rules | Done: `app/vin.py` |
| 2. Model and engine | Done: `app/vin_cars.py` |
| 3. Exact build (paid provider) | Built: `app/vin_paid.py`; off until the 17vin login is in `.env` |
| 4. Parts for that build (paid provider) | Not started: needs the 17vin account |
| 5. Cross-reference | Built: `app/crossref.py`, `/admin/crossref`; grows as links are confirmed and uploaded |
| 6. Part names RU / UZ | Built: `app/names_admin.py`, `/admin/part-names`; names wait for a native speaker's review |

## Layer 1: VIN rules

What a VIN says by itself, free and instant:

1. **Clean:** upper case, spaces and dashes removed, `O` read as `0` and `I` as `1`.
2. **Format:** 17 characters, Latin letters and digits, never `I`, `O` or `Q`.
3. **Check digit (position 9):** cars whose maker code is from the US, Canada or China always
   carry it, so a mismatch is a typo and the VIN is refused. Elsewhere (most European cars) a
   mismatch is only a warning.
4. **Maker and country (positions 1–3):** the `wmi` table, loaded from `app/data/`:
   `wmi_vpic.csv` is NHTSA vPIC's list (US government data, public domain) and `wmi_extra.csv`
   holds codes vPIC lacks (UzAuto `XWB`, China-market and CIS makers), marked to be confirmed
   against real VINs. The country comes from the first two characters (ISO 3780), which say
   where the car was built.
5. **Model year (position 10):** the latest year the code can mean that is not after next year
   (`Y` is 2000 until 2029). Shown only for US, Canadian, Chinese and Korean cars; European makers
   use position 10 for other things.
6. **Saved:** every VIN customers type is stored in `vin_lookups`, valid or not, with what was
   wrong. A VIN the site shows again (saved with the car) is not stored twice.

The storefront checks VINs in the car panel, the reserve form and the basket form, shows the
maker, country and year, and on a mistake shows "Please check your VIN" with pictures of where the
VIN is written. Reservations, baskets and part requests apply the same rules on the server.

API: `POST /api/v1/vin/decode` with `{"vin": "...", "session_id": "...", "source": "car"}`.

### Commands

```bash
python -m app.vin check answer-key.csv   # measure against VINs with known answers
python -m app.vin load-wmi               # reload maker codes from app/data/ into the database
python -m app.vin refresh-vpic           # download vPIC's maker codes again (slow: ~1,800 codes)
```

### Answer key (step 0 of the plan)

A CSV with a header row; `vin` is required, the others are compared when filled in:

| Column | Example | Checked |
|---|---|---|
| `vin` | `WBA…` | must not be refused |
| `make` | `BMW` | against the maker found (any shared word counts) |
| `country` | `DE` | ISO 3166 two-letter code of where the car was built |
| `year` | `2018` | only where the year is trusted (US, CA, CN, KR) |
| `model` | `X5` | against the model layer 2 finds (every word of the shorter name in the longer: `X5` = `X5 xDrive30d`) |
| `market` | `US` | marks US-market cars for the 95% goal; when empty, cars built in the US, Canada or Mexico count |

Layer 1 is done when `check` reports no refused VINs and no wrong makes or countries. Layer 2 is
done when at least 95% of the US-market VINs get the right model from vPIC (`check` prints the
share; `--no-vpic` skips vPIC to work offline).

## Layer 2: Model and engine

For a valid VIN the site looks for the car in three places, cheapest first:

1. **Our cache (`vin_cache`):** every VIN already answered, by vPIC or by a customer. A cached VIN
   is never sent to vPIC again.
2. **NHTSA vPIC:** free, for US-market cars. Only clean answers count (`ErrorCode` 0 and a model
   name). Kept: make, model, year, trim, body, engine size and cylinders, fuel, drive, gearbox,
   plant country. If vPIC can't be reached, nothing is cached and it is asked again next time.
3. **Our patterns (`vds_patterns`):** VIN positions 1–8 and 10 → car. Customers teach them: the
   card asks "Is this your car?"; "yes" adds a vote, "no" takes one away from the wrong guess and
   the customer's own answer becomes a vote for their car. One vote shows the car as *probable*,
   two or more as *confirmed*. One answer per pattern per visitor counts.

   **VIN lists** vote too (source `FILE`). `app/data/vds_seed.csv` holds the patterns of the
   *Vin Codes of Chevrolet Models* list (70 VINs, last saved January 2021; given to us in November
   2026): 54 patterns from 65 VINs, one vote per VIN, each with its site generation where the
   catalogue has it. Migration `20261115_0018` loads it. Only the patterns are in the repository;
   the VINs themselves are in a private answer key kept outside it. The list covers Cobalt, Spark,
   Nexia 1/2/3, Damas, Labo, Matiz, Gentra and Lacetti (`XWB`), and Captiva, Malibu, Orlando,
   Tracker and Impala (`KL1`). Five rows were left out because the label contradicts the VIN and
   the other rows (a "Damas VAN" and two "Ravon 3" with the Nexia 2 code `3L32`, a "Gentra" with
   the Lacetti 1.8 code `5M31`, an "Epica" with a Captiva VIN). The list's two sheets ("Correct"
   and "Wrong" VIN codes) don't say what "wrong" meant, but the "Wrong" sheet's labels agree with
   the "Correct" sheet wherever both have the same pattern.

   vPIC is asked before the patterns, and it reads some GM Korea export VINs as US models: the
   2010–2011 Captiva (`KL1FC6BG`, `KL1FC6CC`) comes back as a clean "Chevrolet Camaro".

When nothing knows the model, the card shows what layer 1 found and lets the customer pick: one
tap on the car already chosen (if the VIN's maker makes it), the site's cars of that maker with
the most parts first (Nexia, Damas, Lacetti… for UzAuto `XWB`), or make, model and year typed in.
A car the site sells parts for becomes the chosen car, with the VIN; any other car is remembered
with the VIN and the customer is told no parts are listed for it yet.

API: `POST /api/v1/vin/car` (`{"vin", "session_id", "lookup_id"}`) and `POST /api/v1/vin/confirm`
(`{"vin", "session_id", "correct", "make", "model", "model_year", "vehicle_id"}`).

Staff page `/admin/vin`: VINs typed per month, the share found for free (cache, vPIC, patterns),
customers' answers, why VINs were refused and maker codes we don't know.

## Layer 3: Exact build (17vin)

Rented from 17vin.com, API 3001 (VIN decoder). For one VIN it gives the maker's catalogue for the
car (`epc`, which layer 4 needs to ask for parts), engine code, gearbox and its code, chassis and
model codes, build date and the maker's own option list.

**When money is spent.** Only when a customer presses "Find the exact build" on the car card, and
only for:

- a valid VIN (layer 1 refuses typos first);
- an imported car: local UzAuto VINs (`XWB…`) never reach 17vin, those cars are picked from the
  menu;
- a VIN not looked up before. Every answer is kept in `vin_builds` (the full response in `raw`).
  A VIN 17vin doesn't know is kept too and asked again only after 30 days;
- within the daily limits: `VIN17_DAILY_LIMIT` lookups for the whole site (default 100) and
  `VIN17_VISITOR_DAILY_LIMIT` per visitor (default 3). Over the limit the customer is asked to
  try tomorrow.

**What a paid answer feeds.** When 17vin matches the VIN exactly and names the model, the model
and engine also go to `vin_cache` (source `PAID`; vPIC's answer for a US car stays) and vote for
the VIN's pattern, so the next car with the same positions 1–8 and 10 is decoded free by layer 2.
The customer still sees "Is this your car?".

**Every call** is logged in `vin_paid_calls`: FOUND, NO_DATA, UNSUPPORTED (brand not covered),
ACCOUNT (login refused or balance used up), ERROR, OFFLINE. `/admin/vin` shows lookups per
month, the estimated cost (`VIN17_PRICE`, default $0.18 per car found), the last failure of the
day and a "Check 17vin balance" button (API 1002).

**Switching it on.** Put the 17vin API login in `.env` and restart the site:

```bash
VIN17_USER=...
VIN17_PASSWORD=...
```

The password is never sent: each request is signed with
`md5(md5(user) + md5(password) + path and query)` (17vin API 1003). Requests go to
`https://api.17vin.com:8443` (`VIN17_URL`).

API: `POST /api/v1/vin/build` with `{"vin", "session_id"}` returns the car card's answer with the
`build`; 409 when it can't be asked (off, or a local car), 429 over the daily limit, 502 when
17vin failed. `POST /api/v1/vin/car` and `/vin/confirm` include `build` and `build_available`.

**Before launch (from the plan):** get public display and permanent storage of 17vin's answers
in writing, and test the import mix first (UAE, Korean-market, Chinese cars), since the provider
may not read them all.

## Layer 5: Cross-reference

One part is sold under many numbers: the carmaker's OE number, a newer OE number, and each
aftermarket brand's own article. `app/crossref.py` leads from a number to every part our
sellers stock for it, in the plan's order and at most two links deep (longer chains drift to
parts that don't fit):

1. **Exact:** parts carrying the number itself (any reference type except a seller's own code).
2. **Newer numbers:** REPLACEMENT links and the `supersessions` table, followed old → new only.
3. **Equivalents:** EQUIVALENT links in `cross_refs`.

**Brand and number go together** (plan step 1): a number stored with a brand (an aftermarket
article) matches only that brand's parts, so Bosch 0986AB1234 is not Febi 0986AB1234. A carmaker
number with no brand matches any part carrying it. Numbers are compared normalised
(`normalize_code`: case, spaces, dashes, dots and slashes ignored); the written form is shown.

**Where links come from** (`cross_refs`, plan step 2: brand A, number A, brand B, number B,
link type, source, date):

- `FILE`: a seller's or catalogue's cross list uploaded on `/admin/crossref` (.xlsx or .csv
  with columns Number A, Number B; Brand A, Brand B and Type optional);
- `MANUAL`: typed in by staff;
- `SELLER`: two numbers a seller lists on one part, **only after staff confirm them**. They are
  not followed on their own: in our price lists such pairs are often a left and a right part
  (tie rod ends 94583708/09, knuckles 96284384/85) or intake and exhaust valves. On 9 November
  2026, 109 pairs were waiting, 37 of them consecutive numbers. The admin page lists them with
  the parts that carry each number alone, consecutive pairs last and flagged;
- later `17VIN` (API 4004) and `TECDOC`, from the same table.

Seller stock (plan step 3) needs no separate table: `supplier_offers` hang on products whose
numbers are in `reference_numbers`, refreshed with every price list.

**Labels** (plan step 5): the part page's "same part, other brands" and number search show each
match as *Original*, *Original, newer number* or *Equivalent (brand)*; a part found only through
a link also shows the numbers it was reached by (`96143402 → 96148970`). In search such parts
come right after the parts carrying the typed number.

**Review** (plan step 6 and the 200 spot checks):

- `/admin/crossref` looks up any number and shows what customers get and how each part was
  reached. "Wrong" on a match hides that part for that number (`cross_ref_checks`); "Reject this
  link" stops a link being followed.
- "Spot check" shows unchecked matches of shared OE numbers; the page counts towards the plan's
  200.
- "Parts reported as not fitting" lists parts buyers marked as not fitting their car (our
  stand-in for returns, which the site does not handle), with their numbers to look up.

Done when (plan): every seller item that fits an answer-key VIN is shown and none that doesn't,
which needs layer 4, and 200 matches are spot-checked by a part-type expert.

## Layer 6: Part names in Russian and Uzbek

Names belong to part types (`categories`), not part numbers: one reviewed type names every part
in it.

- **Four names per type** (plan step 3): `name_uz` (Latin), `name_uz_cyrl`, `name_ru`, `name_en`.
  The Cyrillic names were made by machine (`app.normalization.uzbek_cyrillic`) for all 143 types;
  Russian loanwords need a person (filtri → фильтри, not филтри).
- **Reviewed or not** (plan step 4): `names_reviewed_at` / `names_reviewed_by`. All types start
  unreviewed. `/admin/part-names` lists them most-offered first (the plan's "best-selling
  first"), with how sellers write each type in their price lists (plan step 1), and the reviewer
  edits the four names and ticks Reviewed.
- **Search words** (plan step 5): spoken and misspelled forms ("kalodka", "калодка") added on the
  same page are search aliases pointing at the type's Uzbek name; they follow the type when it is
  renamed. Search also reads the Cyrillic names, so Uzbek typed in Cyrillic finds the type
  directly.
- **Display rule** (plan step 6): in Uzbek the part's Russian name is shown under the Uzbek one
  on search results and the part page; English shows only where nothing else exists.

Done when (plan): the top part types have reviewed Russian and Uzbek names. The catalogue has
128 types and 15 groups, so this is one reviewer's afternoon, not the plan's 2,000.
