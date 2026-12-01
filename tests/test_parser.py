import pytest

from bina_scraper.parser import classify_location, extract_id, normalize_phone, parse_item, parse_summary


@pytest.mark.parametrize(
    "value,expected",
    [
        ("https://bina.az/items/6337564", "6337564"),
        ("https://bina.az/ru/items/6337564?utm=1", "6337564"),
        ("bina.az/items/42", "42"),
        ("6337564", "6337564"),
        ("  123 ", "123"),
        ("https://bina.az/alqi-satqi", None),
        ("", None),
        (None, None),
    ],
)
def test_extract_id(value, expected):
    assert extract_id(value) == expected


def test_parse_item_full(item):
    x = parse_item(item)
    assert x.id == "6337564"
    assert x.url == "https://bina.az/items/6337564"
    assert x.title == "3 otaqlı yeni tikili, 120 m²"
    assert x.description == "Satilir menzil temirli"
    assert x.deal_type == "sale" and x.is_daily_rent is False
    assert x.price == 250000.0 and x.currency == "AZN"
    assert x.rooms == 3 and x.area == 120.5 and x.area_units == "m²"
    assert (x.floor, x.floors_total) == (5, 16)
    assert x.category == "Mənzil" and x.category_id == "1"
    assert x.city == "Bakı" and x.city_id == "1"
    assert x.district == "Nəsimi r."
    assert x.settlement == "1-ci mikrorayon q."
    assert x.metro == "28 May m."
    assert [l.kind for l in x.locations] == ["city", "metro", "district", "settlement"]
    assert x.latitude == pytest.approx(40.4093)
    assert x.seller_type == "agent" and x.seller_name == "Elvin"
    assert x.company == "Elit Emlak"
    assert x.views == 1
    assert x.images == ["https://bina.azstatic.com/a.jpg", "https://bina.azstatic.com/b.jpg"]
    assert x.has_bill_of_sale is True and x.has_mortgage is False


def test_parse_item_rent_daily(item):
    item["breadcrumbs"] = [{"name": "Kirayə", "path": "/kiraye/menziller/gunluk"}]
    item["isPaidDaily"] = True
    x = parse_item(item)
    assert x.deal_type == "rent" and x.is_daily_rent is True


def test_parse_item_fallback_title(item):
    item["metaTags"] = []
    x = parse_item(item)
    assert x.title == "3 otaqlı, Mənzil, 120.5 m², 28 May m."


def test_parse_item_owner_and_zero_price(item):
    item["contactTypeName"] = "mülkiyyətçi"
    item["price"] = {"total": 0, "currency": "AZN"}
    x = parse_item(item)
    assert x.seller_type == "owner"
    assert x.price is None


def test_parse_item_invalid():
    assert parse_item(None) is None
    assert parse_item({}) is None


def test_parse_summary(node):
    s = parse_summary(node)
    assert s.id == "6662858"
    assert s.deal_type == "rent"
    assert s.price == 900.0
    assert s.location == "Elmlər Akademiyası m."
    assert s.company == ""


@pytest.mark.parametrize(
    "name,kind",
    [("Xətai r.", "district"), ("Əhmədli m.", "metro"), ("Badamdar q.", "settlement"), ("Gənclik Mall", "landmark")],
)
def test_classify_location(name, kind):
    assert classify_location(name) == kind


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("(050) 281-70-51", "+994 50 281 70 51"),
        ("+994502817051", "+994 50 281 70 51"),
        ("0502817051", "+994 50 281 70 51"),
        ("12345", "12345"),
    ],
)
def test_normalize_phone(raw, expected):
    assert normalize_phone(raw) == expected


def test_extract_agency():
    from bina_scraper.parser import extract_agency
    assert extract_agency("https://bina.az/agentlikler/maison-group") == "maison-group"
    assert extract_agency("https://bina.az/ru/agentlikler/Maison-Group?page=2") == "maison-group"
    assert extract_agency("maison-group") == "maison-group"
    assert extract_agency("https://bina.az/items/1") is None
