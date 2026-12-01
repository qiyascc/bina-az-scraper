<div align="center">

# bina.az scraper

**Azərbaycan daşınmaz əmlak elanları üçün sürətli və tam bina.az scraper: CLI və REST API**

![python](https://img.shields.io/badge/python-3.9%2B-blue)
![license](https://img.shields.io/badge/license-Attribution%20Required-orange)

**Azərbaycanca** | [English](README.en.md)

</div>

`bina-az-scraper` [bina.az](https://bina.az) saytındakı elanları (mənzil, həyət evi, bağ evi, ofis, qaraj, torpaq, obyekt; satış və kirayə) strukturlaşdırılmış JSON, JSON Lines və ya CSV formatında çıxaran açıq mənbəli Python alətidir. Elanı **linki və ya ID nömrəsi** ilə, **ən yeni N elanı**, **filtrlərlə axtarışı** və **telefon nömrələrini** bir əmrlə və ya bir HTTP sorğusu ilə əldə edə bilərsiniz.

HTML parse etmək əvəzinə bina.az saytının özünün istifadə etdiyi GraphQL API ilə işləyir, ona görə sayt dizaynı dəyişəndə sınmır, sürətlidir və bütün sahələri dəqiq qaytarır.

## Mündəricat

- [İmkanlar](#imkanlar)
- [Quraşdırma](#quraşdırma)
- [Sürətli başlanğıc](#sürətli-başlanğıc)
- [CLI əmrləri](#cli-əmrləri)
- [Filtrlər](#filtrlər)
- [REST API](#rest-api)
- [Python kitabxanası kimi](#python-kitabxanası-kimi)
- [Çıxış nümunəsi](#çıxış-nümunəsi)
- [Proxy, limitlər və mühit dəyişənləri](#proxy-limitlər-və-mühit-dəyişənləri)
- [Docker](#docker)
- [Tez verilən suallar](#tez-verilən-suallar)
- [Hüquqi qeyd](#hüquqi-qeyd)

## İmkanlar

- **Link və ya ID ilə elan**: `https://bina.az/items/6337564` və ya sadəcə `6337564`
- **Ən yeni elanlar**: `newest -n 10` ilə son 10, 100, 1000 elan, bina.az "ən yeni" sıralaması ilə
- **Axtarış və filtrlər**: satış, kirayə, günlük kirayə; şəhər, kateqoriya, otaq sayı, qiymət, sahə, torpaq sahəsi, mərtəbə, rayon, qəsəbə, metro, çıxarış, təmir, ipoteka
- **Sıralama**: ən yeni, qiymət artan/azalan, sahə artan/azalan
- **Telefon nömrələri**: `--phones` bayrağı ilə və ya ayrıca `phones` əmri ilə, `+994 50 123 45 67` formatında
- **Tam məlumat**: başlıq, təsvir, qiymət, valyuta, otaq, sahə, mərtəbə, koordinatlar, ünvan, rayon, qəsəbə, metro, satıcı adı, mülkiyyətçi və ya vasitəçi, agentlik, baxış sayı, yenilənmə tarixi, bütün şəkillər
- **Sürətli xülasə rejimi**: bir sorğuda 50 elan (detal sorğusu olmadan)
- **Paralel yükləmə**: `--workers` ilə eyni anda bir neçə elan
- **Canlı izləmə**: `watch` əmri yeni elanları real vaxtda JSON Lines kimi axıdır
- **Bütün aktiv elanların ID siyahısı**: `sitemap` əmri
- **Agentliyin bütün elanları**: `https://bina.az/agentlikler/maison-group` linki və ya sadəcə `maison-group` ilə elan sayı, ID siyahısı və ya tam məlumat
- **REST API**: FastAPI üzərində, avtomatik Swagger sənədləri (`/docs`), istəyə görə API açarı
- **Çıxış formatları**: JSON, JSON Lines, CSV (Excel üçün)
- **Etibarlılıq**: 403, 429 və 5xx cavablarında avtomatik təkrar cəhd, sorğular arası gecikmə, proxy dəstəyi

## Quraşdırma

Python 3.9 və ya daha yeni versiya lazımdır.

```bash
git clone https://github.com/qiyascc/bina-az-scraper.git
cd bina-az-scraper
pip install ".[api]"
```

Yalnız CLI lazımdırsa (REST API olmadan):

```bash
pip install .
```

Quraşdırmadan sonra `bina-scraper` əmri hazırdır. Alternativ olaraq `python -m bina_scraper` də işləyir.

## Sürətli başlanğıc

```bash
bina-scraper get https://bina.az/items/6337564

bina-scraper get 6337564 --phones

bina-scraper newest -n 10

bina-scraper newest -n 20 --deal rent --city baku --category apartment -f csv -o kiraye.csv

bina-scraper search --deal sale --rooms 3 --price-max 200000 --sort price-asc -n 100

bina-scraper count --deal sale --city baku --category apartment

bina-scraper serve --port 8000
```

## CLI əmrləri

| Əmr | Təsvir |
|---|---|
| `get LINK_OR_ID ...` | Bir və ya bir neçə elanın tam məlumatı |
| `newest -n N` | Ən yeni N elan, tam məlumatla |
| `search` | Filtr və sıralama ilə axtarış |
| `ids -n N` | Yalnız elan ID nömrələri |
| `count` | Filtrə uyğun aktiv elan sayı |
| `phones LINK_OR_ID ...` | Elanın telefon nömrələri |
| `agency LINK_VƏ_YA_SLUG` | Agentliyin bütün elanları (`--ids`, `--details`) |
| `agencies` | Agentliklərin siyahısı |
| `cities` | Şəhər ID və adları |
| `categories` | Kateqoriya ID və adları |
| `locations` | Rayon, qəsəbə və metro ID nömrələri |
| `sitemap` | Saytdakı bütün aktiv elanların ID siyahısı |
| `watch` | Yeni elanları real vaxtda izləmək |
| `serve` | REST API serverini işə salmaq |

### Ümumi bayraqlar

Bu bayraqlar əmrdən **əvvəl** yazılır, məsələn `bina-scraper --delay 1 newest -n 50`.

| Bayraq | Təsvir | Standart |
|---|---|---|
| `--proxy URL` | HTTP(S) proxy, məsələn `http://user:pass@host:port` | `BINA_PROXY` |
| `--timeout SAN` | Sorğu vaxt limiti | `30` |
| `--retries N` | 403, 429, 5xx zamanı təkrar cəhd sayı | `3` |
| `--delay SAN` | Sorğular arası minimum gecikmə | `0` |
| `-v`, `-vv` | Ətraflı log | |
| `-V` | Versiya | |

### Çıxış bayraqları

| Bayraq | Təsvir |
|---|---|
| `-f json\|jsonl\|csv` | Çıxış formatı (standart `json`) |
| `-o FAYL` | Nəticəni fayla yaz |
| `--compact` | JSON-u bir sətirdə yaz |

### `get`

```bash
bina-scraper get 6337564
bina-scraper get https://bina.az/items/6337564 https://bina.az/items/6624551 -p
bina-scraper get -i linkler.txt -w 8 -f jsonl -o elanlar.jsonl
cat linkler.txt | bina-scraper get -i - -f csv > elanlar.csv
bina-scraper get 6337564 --raw
```

| Bayraq | Təsvir |
|---|---|
| `-p`, `--phones` | Telefon nömrələrini də gətir |
| `-i FAYL` | Link və ya ID siyahısını fayldan oxu (`-` stdin deməkdir) |
| `-w N` | Paralel sorğu sayı (standart 4) |
| `--raw` | bina.az API obyektini olduğu kimi çap et |

### `newest`

```bash
bina-scraper newest
bina-scraper newest -n 50 -p
bina-scraper newest -n 200 --summary -f csv -o son200.csv
bina-scraper newest -n 10 --deal daily --city baku
```

| Bayraq | Təsvir |
|---|---|
| `-n N` | Neçə elan (standart 10) |
| `-p` | Telefonlarla |
| `--summary` | Sürətli rejim: detal sorğusu olmadan xülasə sahələr |
| `-w N` | Paralel sorğu sayı |

Bütün [filtrlər](#filtrlər) burada da işləyir.

### `search`

```bash
bina-scraper search --deal sale --category apartment --rooms 2 --price-min 80000 --price-max 150000
bina-scraper search --deal rent --location 8 --repair yes --sort price-asc -n 30 --details
bina-scraper search --category land --land-min 5 --land-max 20 -f csv -o torpaq.csv
```

| Bayraq | Təsvir |
|---|---|
| `-n N` | Maksimum nəticə (standart 50) |
| `-s` | `newest`, `price-asc`, `price-desc`, `area-asc`, `area-desc` |
| `-d`, `--details` | Hər nəticə üçün tam məlumat gətir |
| `-p` | `--details` ilə birlikdə telefonları da gətir |

### `watch`

Yeni elan çıxan kimi onu stdout-a JSON Lines kimi yazır. Botlar, bildirişlər və öz bazanızı doldurmaq üçün idealdır.

```bash
bina-scraper watch --interval 30 --deal sale --city baku >> yeni.jsonl
bina-scraper watch --ids-only
```

### `agency`, `agencies`

Agentlik linki, slug və ya ID ilə. Bütün filtrlər də işləyir.

```bash
bina-scraper agency https://bina.az/agentlikler/maison-group --ids
bina-scraper agency maison-group -d -f csv -o maison.csv
bina-scraper agency maison-group --deal rent
bina-scraper agencies --name maison
```

`--ids` nəticəsi:

```json
{"agency": {"id": "1558", "slug": "maison-group", "name": "Maison Group", "items_count": 62}, "count": 62, "ids": ["6671579", "6620331"]}
```

### `sitemap`, `ids`, `count`, `cities`, `categories`, `locations`

```bash
bina-scraper sitemap > butun_idler.txt
bina-scraper ids -n 1000 --deal rent > kiraye_idler.txt
bina-scraper count --category house --city baku
bina-scraper cities
bina-scraper locations --city-slug baki -f csv
```

## Filtrlər

`newest`, `search`, `ids`, `count`, `watch` əmrlərində və REST API-də eyni filtrlər var.

| CLI bayrağı | API parametri | Təsvir |
|---|---|---|
| `--deal` | `deal` | `sale` (satış), `rent` (kirayə), `daily` (günlük kirayə) |
| `--city` | `city` | Şəhər ID və ya ad: `baku`, `ganja`, `sumqayit`, `xirdalan`, `lankaran`, `sheki`, `gabala`, `nakhchivan` |
| `--category` | `category` | `apartment` (mənzil), `house` (həyət evi, bağ evi), `office`, `garage`, `land` (torpaq), `commercial` (obyekt) və ya ID |
| `--rooms` | `rooms` | Otaq sayı, məsələn `2` və ya `5+` |
| `--price-min`, `--price-max` | `price_min`, `price_max` | Qiymət aralığı (AZN) |
| `--area-min`, `--area-max` | `area_min`, `area_max` | Sahə aralığı (m²) |
| `--land-min`, `--land-max` | `land_min`, `land_max` | Torpaq sahəsi (sot) |
| `--floor-min`, `--floor-max` | `floor_min`, `floor_max` | Mərtəbə aralığı |
| `--first-floor yes\|no` | `first_floor` | Birinci mərtəbə |
| `--last-floor yes\|no` | `last_floor` | Sonuncu mərtəbə |
| `--location ID` | `location` | Rayon, qəsəbə və ya metro ID (təkrarlana bilər) |
| `--bill-of-sale yes\|no` | `bill_of_sale` | Çıxarış (kupça) var |
| `--repair yes\|no` | `repair` | Təmirli |
| `--mortgage yes\|no` | `mortgage` | İpoteka mümkündür |

Location ID nömrələrini `bina-scraper locations` ilə tapa bilərsiniz.

## REST API

```bash
bina-scraper serve --host 0.0.0.0 --port 8000
```

Swagger sənədləri: `http://localhost:8000/docs`

| Metod | Yol | Təsvir |
|---|---|---|
| `GET` | `/health` | Server vəziyyəti |
| `GET` | `/listings/{id}` | ID ilə elan (`?phones=true`, `?raw=true`) |
| `GET` | `/listing?url=...` | bina.az linki ilə elan |
| `POST` | `/listings` | Toplu: `{"refs": ["6337564", "https://bina.az/items/..."], "phones": false}`, 2000-ə qədər |
| `GET` | `/newest?limit=10` | Ən yeni elanlar (`details`, `phones` və filtrlər) |
| `GET` | `/newest/ids?limit=10` | Ən yeni elanların ID nömrələri |
| `GET` | `/search` | Axtarış (`sort`, `limit`, `details`, `phones` və filtrlər) |
| `GET` | `/count` | Filtrə uyğun elan sayı |
| `GET` | `/phones/{id}` | Telefon nömrələri |
| `GET` | `/agency?ref=...` | Agentlik linki, slug və ya ID ilə: agentlik məlumatı, elan sayı və bütün ID-lər |
| `GET` | `/agencies/{slug_or_id}` | Eyni, yolda slug və ya ID ilə (filtrlər də işləyir) |
| `GET` | `/agencies/{slug_or_id}/listings` | Agentliyin bütün elanları tam məlumatla (`details=false` sürətli rejim, `phones`) |
| `GET` | `/agencies?name=...` | Agentliklərin siyahısı |
| `GET` | `/cities`, `/categories`, `/locations` | Arayış siyahıları |

Nümunələr:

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

**API açarı.** `BINA_API_KEY` mühit dəyişəni təyin olunarsa, bütün sorğular `X-API-Key` başlığı tələb edir (`/health` istisna):

```bash
BINA_API_KEY=gizli bina-scraper serve
curl -H "X-API-Key: gizli" "http://localhost:8000/newest?limit=5"
```

## Python kitabxanası kimi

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

## Çıxış nümunəsi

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

`seller_type`: `owner` (mülkiyyətçi), `agent` (vasitəçi) və ya `unknown`.

## Proxy, limitlər və mühit dəyişənləri

Elan məlumatları adətən proxy olmadan gəlir. Telefon endpointi (`/items/{id}/phones`) Cloudflare arxasındadır və çox sorğu göndərəndə və ya data mərkəzi IP ünvanlarından 403 qaytara bilər. Bu halda `--proxy` (və ya `BINA_PROXY`) ilə rezident proxy istifadə edin və `--delay` ilə sürəti azaldın. Scraper 403 və 429 cavablarında özü avtomatik təkrar cəhd edir.

| Dəyişən | Təsvir | Standart |
|---|---|---|
| `BINA_PROXY` | HTTP(S) proxy URL | boş |
| `BINA_API_KEY` | REST API açarı | boş (açarsız) |
| `BINA_TIMEOUT` | Sorğu vaxt limiti (saniyə) | `30` |
| `BINA_RETRIES` | Təkrar cəhd sayı | `3` |
| `BINA_DELAY` | Sorğular arası gecikmə (saniyə) | `0` |
| `BINA_WORKERS` | API daxilində paralel sorğu sayı | `4` |
| `BINA_MAX_LIMIT` | API-də maksimum `limit` | `500` |
| `BINA_USER_AGENT` | Xüsusi User-Agent | Chrome |

## Docker

```bash
docker build -t bina-az-scraper .
docker run -p 8000:8000 -e BINA_API_KEY=gizli bina-az-scraper
docker run --rm bina-az-scraper newest -n 5
```

## Testlər

```bash
pip install ".[dev]"
pytest
```

Testlər şəbəkəyə çıxmadan işləyir.

## Tez verilən suallar

**bina.az elanlarını necə yükləyim?**
`bina-scraper newest -n 1000 -f csv -o bina.csv` son 1000 elanı Excel ilə açıla bilən CSV faylına yazır.

**bina.az linkindən məlumatı necə çıxarım?**
`bina-scraper get https://bina.az/items/ID` və ya API ilə `GET /listing?url=...`.

**Yalnız kirayə və ya yalnız satış elanları?**
`--deal rent`, `--deal sale` və ya günlük kirayə üçün `--deal daily`.

**Sayt dizaynı dəyişəndə işləməyi dayandıracaq?**
Xeyr. Scraper HTML yox, bina.az saytının öz GraphQL API-si ilə işləyir.

**Köhnə (silinmiş) elanları gətirə bilərmi?**
bina.az müddəti bitmiş elanları silir, ona görə yalnız saytda hələ mövcud olan elanlar əlçatandır. Tarixçə saxlamaq üçün `watch` əmri ilə öz bazanızı doldurun.

## Hüquqi qeyd

Bu layihə bina.az ilə əlaqəli deyil və onun tərəfindən dəstəklənmir. Alətdən məsuliyyətlə istifadə edin: saytın istifadə şərtlərinə və Azərbaycan Respublikasının fərdi məlumatlar haqqında qanunvericiliyinə əməl edin, serverə həddən artıq yük verməyin (`--delay`), telefon nömrələri kimi şəxsi məlumatları qanuni məqsəd olmadan yaymayın.

## Lisenziya

**bina-az-scraper Attribution License.** Pulsuz istifadə, dəyişdirmə və paylaşma olar, ancaq bir şərtlə: **müəllifə kredit vermək məcburidir.**

Bu kodu (tam və ya qismən, dəyişdirilmiş və ya olduğu kimi) hər hansı layihədə, məhsulda, saytda, tətbiqdə, API-də, botda, tədqiqatda və ya dərc olunan datasetdə istifadə edirsinizsə, görünən yerdə (README, sənədlər, "Haqqında" səhifəsi, saytın footer hissəsi və ya datasetin təsviri) müəllifi qeyd etməlisiniz:

```markdown
Powered by [bina-az-scraper](https://github.com/qiyascc/bina-az-scraper) by [qiyascc](https://github.com/qiyascc)
```

Kredit verilmədən istifadə **qadağandır** və lisenziya hüquqları avtomatik olaraq ləğv olunur. Kreditsiz istifadə üçün müəllifdən yazılı icazə lazımdır. Tam mətn: [LICENSE](LICENSE), hazır kredit nümunələri: [NOTICE](NOTICE).

---

**Açar sözlər:** bina.az scraper, bina az scraper, bina.az parser, bina.az API, bina az elanlar, scraper azerbaijan, azerbaijan real estate scraper, Bakı daşınmaz əmlak, əmlak elanları, mənzil elanları, kirayə evlər, Python web scraping, REST API
