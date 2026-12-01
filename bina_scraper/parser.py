from __future__ import annotations

import re
from typing import Any, Optional

from .models import Listing, Location, Summary

BASE_URL = "https://bina.az"

_ID_PATTERNS = (
    re.compile(r"bina\.az/(?:[a-z]{2}/)?items/(\d+)"),
    re.compile(r"/items/(\d+)"),
    re.compile(r"^\s*(\d+)\s*$"),
)

_EM_DASH = "\u2014"
_WS = re.compile(r"\s+")


def extract_id(value: Any) -> Optional[str]:
    text = str(value or "").strip()
    for pattern in _ID_PATTERNS:
        m = pattern.search(text)
        if m:
            return m.group(1)
    return None


_AGENCY_PATTERNS = (
    re.compile(r"bina\.az/(?:[a-z]{2}/)?(?:agentlikler|agencies)/([A-Za-z0-9_-]+)"),
    re.compile(r"^/?(?:agentlikler|agencies)/([A-Za-z0-9_-]+)"),
    re.compile(r"^\s*([A-Za-z0-9_-]+)\s*/?\s*$"),
)


def extract_agency(value: Any) -> Optional[str]:
    text = str(value or "").strip()
    for pattern in _AGENCY_PATTERNS:
        m = pattern.search(text)
        if m:
            return m.group(1).lower()
    return None


def listing_url(listing_id: str) -> str:
    return f"{BASE_URL}/items/{listing_id}"


def clean(value: Any) -> str:
    if value is None:
        return ""
    return _WS.sub(" ", str(value).replace("\xa0", " ")).strip()


def to_float(value: Any) -> Optional[float]:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    m = re.search(r"\d+", str(value or ""))
    return int(m.group(0)) if m else None


def classify_location(name: str) -> str:
    low = (name or "").strip().lower()
    if low.endswith(" r.") or low.endswith(" r"):
        return "district"
    if low.endswith(" q.") or low.endswith(" q"):
        return "settlement"
    if low.endswith(" m.") or low.endswith(" m"):
        return "metro"
    return "landmark"


def deal_of(item: dict, text: str = "") -> tuple[str, bool]:
    paths = " ".join((b or {}).get("path", "") for b in item.get("breadcrumbs") or [])
    daily = bool(item.get("isPaidDaily")) or "/gunluk" in paths
    if daily:
        return "rent", True
    if "/kiraye" in paths or "/icare" in paths:
        return "rent", False
    if "/alqi-satqi" in paths or "/satis" in paths:
        return "sale", False
    leased = item.get("isLeased")
    if leased is True:
        return "rent", False
    if leased is False:
        return "sale", False
    low = text.lower()
    if "kirayə" in low or "kiraye" in low or "icarə" in low:
        return "rent", False
    if "satıl" in low or "satış" in low or "satis" in low:
        return "sale", False
    return "unknown", False


def seller_type_of(raw: str) -> str:
    low = (raw or "").lower()
    if any(w in low for w in ("vasit", "agent", "rieltor", "makler")):
        return "agent"
    if any(w in low for w in ("sahib", "mülkiyyət", "mulkiyyet", "owner")):
        return "owner"
    return "unknown"


def title_of(item: dict) -> str:
    raw = ""
    for tag in item.get("metaTags") or []:
        if (tag or {}).get("name") == "title":
            raw = tag.get("content") or ""
            break
    raw = re.sub(r"\s*\(\d+\)\s*$", "", raw)
    raw = re.sub(r",[^," + _EM_DASH + r"]+,\s*Azərbaycan\s*$", "", raw)
    return clean(re.sub(r"\s*" + _EM_DASH + r"\s*", ", ", raw))


def fallback_title(item: dict, listing: Listing) -> str:
    bits = []
    if listing.rooms:
        bits.append(f"{listing.rooms} otaqlı")
    if listing.category:
        bits.append(listing.category)
    if listing.area:
        bits.append(f"{listing.area:g} {listing.area_units or 'm²'}")
    loc = clean((item.get("location") or {}).get("fullName"))
    if loc:
        bits.append(loc)
    return ", ".join(bits)


def parse_item(item: dict) -> Optional[Listing]:
    if not isinstance(item, dict) or not item.get("id"):
        return None
    lid = str(item["id"])
    path = item.get("path")
    listing = Listing(id=lid, url=BASE_URL + path if path else listing_url(lid))
    listing.state = clean(item.get("state"))
    listing.description = clean(item.get("description"))

    price = item.get("price") or {}
    total = price.get("total")
    if total not in (None, 0, "0"):
        listing.price = to_float(total)
        listing.currency = clean(price.get("currency")) or "AZN"
    listing.price_per_unit = to_float(price.get("perAre"))

    listing.rooms = to_int(item.get("rooms"))
    area = item.get("area") or {}
    listing.area = to_float(area.get("value"))
    listing.area_units = clean(area.get("units")) or None
    land = item.get("landArea") or {}
    if to_float(land.get("value")):
        listing.land_area = to_float(land.get("value"))
        listing.land_area_units = clean(land.get("units")) or None
    if isinstance(item.get("floor"), int):
        listing.floor = item["floor"]
    if isinstance(item.get("floors"), int):
        listing.floors_total = item["floors"]

    category = item.get("category") or {}
    listing.category = clean(category.get("name"))
    listing.category_id = str(category["id"]) if category.get("id") else None

    listing.title = title_of(item) or fallback_title(item, listing)
    listing.deal_type, listing.is_daily_rent = deal_of(item, f"{listing.title} {listing.description}")

    listing.has_bill_of_sale = item.get("hasBillOfSale")
    listing.has_repair = item.get("hasRepair")
    listing.has_mortgage = item.get("hasMortgage")
    listing.has_internal_loan = item.get("hasInternalLoan")

    listing.latitude = to_float(item.get("latitude"))
    listing.longitude = to_float(item.get("longitude"))
    listing.address = clean(item.get("address"))
    _locations(item, listing)

    contact_type = clean(item.get("contactTypeName"))
    listing.seller_type = seller_type_of(contact_type)
    listing.seller_name = clean(item.get("contactName"))
    listing.company = clean((item.get("company") or {}).get("name"))

    listing.views = to_int(item.get("views"))
    listing.updated_at = item.get("updatedAt") or None
    listing.images = [p["full"] for p in item.get("photos") or [] if (p or {}).get("full")]
    return listing


def _locations(item: dict, listing: Listing) -> None:
    city = item.get("city") or {}
    if city.get("name"):
        listing.city = clean(city["name"])
        listing.city_id = str(city["id"]) if city.get("id") else None
        listing.locations.append(Location(kind="city", name=listing.city, id=listing.city_id))
    seen: set[tuple[str, str]] = set()
    candidates = []
    if (item.get("location") or {}).get("fullName"):
        candidates.append(item["location"])
    candidates += item.get("nearestLocations") or []
    for loc in candidates:
        name = clean((loc or {}).get("fullName"))
        if not name:
            continue
        kind = classify_location(name)
        if (kind, name) in seen:
            continue
        seen.add((kind, name))
        listing.locations.append(
            Location(kind=kind, name=name, id=str(loc["id"]) if loc.get("id") else None, path=loc.get("path"))
        )
        if kind == "district" and not listing.district:
            listing.district = name
        elif kind == "settlement" and not listing.settlement:
            listing.settlement = name
        elif kind == "metro" and not listing.metro:
            listing.metro = name


def parse_summary(node: dict) -> Optional[Summary]:
    if not isinstance(node, dict) or not node.get("id"):
        return None
    lid = str(node["id"])
    path = node.get("path")
    summary = Summary(id=lid, url=BASE_URL + path if path else listing_url(lid))
    summary.deal_type, summary.is_daily_rent = deal_of(node)
    price = node.get("price") or {}
    if price.get("total") not in (None, 0, "0"):
        summary.price = to_float(price.get("total"))
        summary.currency = clean(price.get("currency")) or "AZN"
    summary.rooms = to_int(node.get("rooms"))
    area = node.get("area") or {}
    summary.area = to_float(area.get("value"))
    summary.area_units = clean(area.get("units")) or None
    if isinstance(node.get("floor"), int):
        summary.floor = node["floor"]
    if isinstance(node.get("floors"), int):
        summary.floors_total = node["floors"]
    summary.city = clean((node.get("city") or {}).get("name"))
    summary.location = clean((node.get("location") or {}).get("fullName"))
    summary.has_bill_of_sale = node.get("hasBillOfSale")
    summary.has_repair = node.get("hasRepair")
    summary.has_mortgage = node.get("hasMortgage")
    summary.company = clean((node.get("company") or {}).get("name"))
    summary.updated_at = node.get("updatedAt") or None
    return summary


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("994") and len(digits) == 12:
        digits = digits[3:]
    elif digits.startswith("0") and len(digits) == 10:
        digits = digits[1:]
    if len(digits) == 9:
        return f"+994 {digits[:2]} {digits[2:5]} {digits[5:7]} {digits[7:]}"
    return clean(raw)
