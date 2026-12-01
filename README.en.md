<div align="center">

# bina.az scraper

**Fast, complete bina.az scraper for Azerbaijan real estate listings: CLI and REST API**

![python](https://img.shields.io/badge/python-3.9%2B-blue)
![license](https://img.shields.io/badge/license-Attribution%20Required-orange)

[Azərbaycanca](README.md) | **English**

</div>

`bina-az-scraper` is an open source Python tool that extracts listings from [bina.az](https://bina.az), the largest real estate marketplace in Azerbaijan (apartments, houses, villas, offices, garages, land, commercial property; sale and rent), as structured JSON, JSON Lines or CSV. Fetch a listing **by link or id**, grab the **newest N listings**, run **filtered searches** and get **phone numbers**, all with one command or one HTTP request.

Instead of parsing HTML it talks to the same GraphQL API the bina.az website uses, so it does not break when the site layout changes, it is fast, and every field comes back exact.

## Contents

- [Features](#features)
- [Installation](#installation)
- [Quick start](#quick-start)
- [CLI commands](#cli-commands)
- [Filters](#filters)
- [REST API](#rest-api)
- [Use as a Python library](#use-as-a-python-library)
- [Output example](#output-example)
- [Proxies, limits and environment variables](#proxies-limits-and-environment-variables)
- [Docker](#docker)
- [FAQ](#faq)
- [Legal notice](#legal-notice)

## Features

- **Listing by link or id**: `https://bina.az/items/6337564` or just `6337564`
- **Newest listings**: the latest 10, 100 or 1000 with `newest -n 10`, in bina.az "newest" order
- **Search and filters**: sale, rent, daily rent; city, category, rooms, price, area, land area, floor, district, settlement, metro, bill of sale, renovation, mortgage
- **Sorting**: newest, price ascending/descending, area ascending/descending
- **Phone numbers**: with the `--phones` flag or the `phones` command, formatted as `+994 50 123 45 67`
- **Full data**: title, description, price, currency, rooms, area, floor, coordinates, address, district, settlement, metro, seller name, owner or agent, agency, view count, update time, every photo
- **Fast summary mode**: 50 listings per request (no detail calls)
- **Parallel fetching**: several listings at once with `--workers`
- **Live monitoring**: the `watch` command streams new listings in real time as JSON Lines
- **Every active listing id**: the `sitemap` command
- **Every listing of an agency**: by link `https://bina.az/agentlikler/maison-group` or just `maison-group`, as a count, an id list or full details
- **REST API**: built on FastAPI, automatic Swagger docs (`/docs`), optional API key
- **Output formats**: JSON, JSON Lines, CSV (opens in Excel)
- **Reliable**: automatic retries on 403, 429 and 5xx, request throttling, proxy support

## Installation

Requires Python 3.9 or newer.

```bash
git clone https://github.com/qiyascc/bina-az-scraper.git
cd bina-az-scraper
pip install ".[api]"
```

CLI only (without the REST API):

```bash
pip install .
```

After installing, the `bina-scraper` command is available. `python -m bina_scraper` works too.

## Quick start

```bash
bina-scraper get https://bina.az/items/6337564

bina-scraper get 6337564 --phones

bina-scraper newest -n 10

bina-scraper newest -n 20 --deal rent --city baku --category apartment -f csv -o rent.csv

bina-scraper search --deal sale --rooms 3 --price-max 200000 --sort price-asc -n 100

bina-scraper count --deal sale --city baku --category apartment

bina-scraper serve --port 8000
```

## CLI commands

| Command | Description |
|---|---|
| `get LINK_OR_ID ...` | Full details of one or more listings |
| `newest -n N` | The newest N listings with full details |
| `search` | Search with filters and sorting |
| `ids -n N` | Listing ids only |
| `count` | Number of active listings matching the filters |
| `phones LINK_OR_ID ...` | Phone numbers of a listing |
| `agency LINK_OR_SLUG` | Every listing of an agency (`--ids`, `--details`) |
| `agencies` | List of agencies |
| `cities` | City ids and names |
| `categories` | Category ids and names |
| `locations` | District, settlement and metro ids |
| `sitemap` | Every active listing id on the site |
| `watch` | Follow new listings in real time |
| `serve` | Start the REST API server |

### Global flags

These go **before** the command, for example `bina-scraper --delay 1 newest -n 50`.

| Flag | Description | Default |
|---|---|---|
| `--proxy URL` | HTTP(S) proxy, for example `http://user:pass@host:port` | `BINA_PROXY` |
| `--timeout SEC` | Request timeout | `30` |
| `--retries N` | Retries on 403, 429, 5xx | `3` |
| `--delay SEC` | Minimum delay between requests | `0` |
| `-v`, `-vv` | Verbose logging | |
| `-V` | Version | |

### Output flags

| Flag | Description |
|---|---|
| `-f json\|jsonl\|csv` | Output format (default `json`) |
| `-o FILE` | Write the result to a file |
| `--compact` | Single line JSON |

### `get`

```bash
bina-scraper get 6337564
bina-scraper get https://bina.az/items/6337564 https://bina.az/items/6624551 -p
bina-scraper get -i links.txt -w 8 -f jsonl -o listings.jsonl
cat links.txt | bina-scraper get -i - -f csv > listings.csv
bina-scraper get 6337564 --raw
```

| Flag | Description |
|---|---|
| `-p`, `--phones` | Also fetch phone numbers |
| `-i FILE` | Read links or ids from a file (`-` means stdin) |
| `-w N` | Parallel requests (default 4) |
| `--raw` | Print the raw bina.az API object |

### `newest`

```bash
bina-scraper newest
bina-scraper newest -n 50 -p
bina-scraper newest -n 200 --summary -f csv -o latest200.csv
bina-scraper newest -n 10 --deal daily --city baku
```

| Flag | Description |
|---|---|
| `-n N` | How many listings (default 10) |
| `-p` | Include phones |
| `--summary` | Fast mode: summary fields only, no detail requests |
| `-w N` | Parallel requests |

Every [filter](#filters) works here too.

### `search`

```bash
bina-scraper search --deal sale --category apartment --rooms 2 --price-min 80000 --price-max 150000
bina-scraper search --deal rent --location 8 --repair yes --sort price-asc -n 30 --details
bina-scraper search --category land --land-min 5 --land-max 20 -f csv -o land.csv
```

| Flag | Description |
|---|---|
| `-n N` | Maximum results (default 50) |
| `-s` | `newest`, `price-asc`, `price-desc`, `area-asc`, `area-desc` |
| `-d`, `--details` | Fetch full details for every result |
| `-p` | With `--details`, also fetch phones |

### `watch`

Writes every new listing to stdout as JSON Lines the moment it appears. Great for bots, alerts and filling your own database.

```bash
bina-scraper watch --interval 30 --deal sale --city baku >> new.jsonl
bina-scraper watch --ids-only
```

### `agency`, `agencies`

By agency link, slug or id. All filters work too.

```bash
bina-scraper agency https://bina.az/agentlikler/maison-group --ids
bina-scraper agency maison-group -d -f csv -o maison.csv
bina-scraper agency maison-group --deal rent
bina-scraper agencies --name maison
```

`--ids` output:

```json
{"agency": {"id": "1558", "slug": "maison-group", "name": "Maison Group", "items_count": 62}, "count": 62, "ids": ["6671579", "6620331"]}
```

### `sitemap`, `ids`, `count`, `cities`, `categories`, `locations`

```bash
bina-scraper sitemap > all_ids.txt
bina-scraper ids -n 1000 --deal rent > rent_ids.txt
bina-scraper count --category house --city baku
bina-scraper cities
bina-scraper locations --city-slug baki -f csv
```

## Filters

The same filters work in `newest`, `search`, `ids`, `count`, `watch` and in the REST API.

| CLI flag | API parameter | Description |
|---|---|---|
| `--deal` | `deal` | `sale`, `rent`, `daily` (daily rent) |
| `--city` | `city` | City id or name: `baku`, `ganja`, `sumqayit`, `xirdalan`, `lankaran`, `sheki`, `gabala`, `nakhchivan` |
| `--category` | `category` | `apartment`, `house` (house or villa), `office`, `garage`, `land`, `commercial` or an id |
| `--rooms` | `rooms` | Room count, for example `2` or `5+` |
| `--price-min`, `--price-max` | `price_min`, `price_max` | Price range (AZN) |
| `--area-min`, `--area-max` | `area_min`, `area_max` | Area range (m²) |
| `--land-min`, `--land-max` | `land_min`, `land_max` | Land area (sot, 100 m²) |
| `--floor-min`, `--floor-max` | `floor_min`, `floor_max` | Floor range |
| `--first-floor yes\|no` | `first_floor` | Ground floor |
| `--last-floor yes\|no` | `last_floor` | Top floor |
| `--location ID` | `location` | District, settlement or metro id (repeatable) |
| `--bill-of-sale yes\|no` | `bill_of_sale` | Has a title deed (kupcha) |
| `--repair yes\|no` | `repair` | Renovated |
| `--mortgage yes\|no` | `mortgage` | Mortgage available |

Find location ids with `bina-scraper locations`.

## REST API

```bash
bina-scraper serve --host 0.0.0.0 --port 8000
```

Swagger docs: `http://localhost:8000/docs`

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Server status |
| `GET` | `/listings/{id}` | Listing by id (`?phones=true`, `?raw=true`) |
| `GET` | `/listing?url=...` | Listing by bina.az link |
| `POST` | `/listings` | Batch: `{"refs": ["6337564", "https://bina.az/items/..."], "phones": false}`, up to 2000 |
| `GET` | `/newest?limit=10` | Newest listings (`details`, `phones` and filters) |
| `GET` | `/newest/ids?limit=10` | Ids of the newest listings |
| `GET` | `/search` | Search (`sort`, `limit`, `details`, `phones` and filters) |
| `GET` | `/count` | Number of listings matching the filters |
| `GET` | `/phones/{id}` | Phone numbers |
| `GET` | `/agency?ref=...` | By agency link, slug or id: agency info, listing count and every id |
| `GET` | `/agencies/{slug_or_id}` | Same, with the slug or id in the path (filters work too) |
| `GET` | `/agencies/{slug_or_id}/listings` | Every listing of the agency with full details (`details=false` for fast mode, `phones`) |
| `GET` | `/agencies?name=...` | List of agencies |
| `GET` | `/cities`, `/categories`, `/locations` | Reference lists |

Examples:

```bash
curl "http://localhost:8000/listings/6337564?phones=true"
curl "http://localhost:8000/listing?url=https://bina.az/items/6337564"
curl "http://localhost:8000/newest?limit=10"
curl "http://localhost:8000/newest?limit=50&details=false&deal=rent&city=baku"
curl "http://localhost:8000/search?deal=sale&category=apartment&rooms=3&price_max=200000&sort=price-asc"
curl "http://localhost:8000/count?category=land&city=baku"
curl "http://localhost:8000/agency?ref=https://bina.az/agentlikler/maison-group"
curl "http://localhost:8000/agencies/maison-group/listings"
curl -X POST http://localhost:8000/listings -H "Content-Type: application/json" -d '{"refs":["6337564","6624551"],"phones":true}'
```

**API key.** When `BINA_API_KEY` is set, every request except `/health` needs an `X-API-Key` header:

```bash
BINA_API_KEY=secret bina-scraper serve
curl -H "X-API-Key: secret" "http://localhost:8000/newest?limit=5"
```

## Use as a Python library

```python
from bina_scraper import BinaClient, SearchFilter

client = BinaClient(delay=0.5)

listing = client.get_listing("https://bina.az/items/6337564", phones=True)
print(listing.title, listing.price, listing.currency, listing.phones)

for item in client.newest(limit=10):
    print(item.id, item.price, item.district)

f = SearchFilter(deal="sale", city="baku", category="apartment", rooms="2", price_max=150000)
for s in client.iter_search(f, sort="price-asc", limit=100):
    print(s.id, s.price, s.location)

print(client.count(SearchFilter(deal="rent")))
```

## Output example

```json
{
  "id": "6337564",
  "url": "https://bina.az/items/6337564",
  "title": "Obyekt, 3900 m², 28 May m.",
  "description": "İcarəyə obyekt, Azadlıq prospektində...",
  "deal_type": "rent",
  "is_daily_rent": false,
  "category": "Obyekt",
  "category_id": "10",
  "price": 51300.0,
  "currency": "AZN",
  "price_per_unit": null,
  "rooms": null,
  "area": 3900.0,
  "area_units": "m²",
  "land_area": null,
  "land_area_units": null,
  "floor": null,
  "floors_total": null,
  "city": "Bakı",
  "city_id": "1",
  "district": "Nəsimi r.",
  "settlement": "",
  "metro": "28 May m.",
  "address": "Abbas Zamanov 8",
  "locations": [
    {"kind": "city", "name": "Bakı", "id": "1", "path": null},
    {"kind": "metro", "name": "28 May m.", "id": "8", "path": "/baki/28-may"},
    {"kind": "district", "name": "Nəsimi r.", "id": "190", "path": "/baki/nesimi"},
    {"kind": "landmark", "name": "Sirk", "id": "183", "path": "/baki/sirk"}
  ],
  "latitude": 40.384265,
  "longitude": 49.843924,
  "has_bill_of_sale": false,
  "has_repair": false,
  "has_mortgage": false,
  "has_internal_loan": false,
  "seller_name": "Əli",
  "seller_type": "owner",
  "company": "",
  "phones": ["+994 50 123 45 67"],
  "views": 3680,
  "updated_at": "2026-11-27T18:02:06+04:00",
  "state": "PUBLISHED",
  "images": [
    "https://bina.azstatic.com/uploads/full/2026%2F07%2F31%2F...%2F64436_XiR5kdxmrTJmV2v_DQwmJw.jpg"
  ]
}
```

`seller_type` is `owner`, `agent` or `unknown`.

## Proxies, limits and environment variables

Listing data usually comes through without a proxy. The phone endpoint (`/items/{id}/phones`) sits behind Cloudflare and may answer 403 under heavy use or from datacenter IPs. In that case use a residential proxy with `--proxy` (or `BINA_PROXY`) and slow down with `--delay`. The scraper retries 403 and 429 responses on its own.

| Variable | Description | Default |
|---|---|---|
| `BINA_PROXY` | HTTP(S) proxy URL | empty |
| `BINA_API_KEY` | REST API key | empty (no key) |
| `BINA_TIMEOUT` | Request timeout (seconds) | `30` |
| `BINA_RETRIES` | Retry count | `3` |
| `BINA_DELAY` | Delay between requests (seconds) | `0` |
| `BINA_WORKERS` | Parallel requests inside the API | `4` |
| `BINA_MAX_LIMIT` | Maximum `limit` in the API | `500` |
| `BINA_USER_AGENT` | Custom User-Agent | Chrome |

## Docker

```bash
docker build -t bina-az-scraper .
docker run -p 8000:8000 -e BINA_API_KEY=secret bina-az-scraper
docker run --rm bina-az-scraper newest -n 5
```

## Tests

```bash
pip install ".[dev]"
pytest
```

The tests run fully offline.

## FAQ

**How do I download bina.az listings?**
`bina-scraper newest -n 1000 -f csv -o bina.csv` writes the latest 1000 listings to a CSV file you can open in Excel.

**How do I extract data from a bina.az link?**
`bina-scraper get https://bina.az/items/ID`, or `GET /listing?url=...` on the API.

**Only rentals or only sales?**
`--deal rent`, `--deal sale`, or `--deal daily` for daily rentals.

**Will it break when the site design changes?**
No. It uses the bina.az GraphQL API, not the HTML.

**Can it fetch old (deleted) listings?**
bina.az removes expired listings, so only listings still on the site are available. To keep history, fill your own database with the `watch` command.

## Legal notice

This project is not affiliated with or endorsed by bina.az. Use it responsibly: respect the site's terms of use and the personal data laws of the Republic of Azerbaijan, do not overload the servers (`--delay`), and do not redistribute personal data such as phone numbers without a lawful purpose.

## License

**bina-az-scraper Attribution License.** Free to use, modify and share, on one condition: **crediting the author is mandatory.**

If you use this code (in whole or in part, modified or not) in any project, product, website, application, API, bot, research work or published dataset, you must credit the author in a visible place (README, documentation, "About" page, website footer or dataset description):

```markdown
Powered by [bina-az-scraper](https://github.com/qiyascc/bina-az-scraper) by [qiyascc](https://github.com/qiyascc)
```

Use without credit is **not permitted** and automatically terminates the license. Use without attribution requires written permission from the author. Full text: [LICENSE](LICENSE), ready made credit snippets: [NOTICE](NOTICE).

---

**Keywords:** bina.az scraper, bina az scraper, bina.az parser, bina.az API, bina az listings, scraper azerbaijan, azerbaijan real estate scraper, Baku real estate, Baku apartments, property listings Azerbaijan, Python web scraping, REST API
