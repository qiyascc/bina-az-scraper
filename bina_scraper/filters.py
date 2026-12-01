from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from typing import Any, Optional

SORTS = {
    "newest": "BUMPED_AT_DESC",
    "price-asc": "PRICE_ASC",
    "price-desc": "PRICE_DESC",
    "area-asc": "AREA_ASC",
    "area-desc": "AREA_DESC",
}

DEALS = ("sale", "rent", "daily")

CATEGORY_ALIASES = {
    "apartment": "1",
    "menzil": "1",
    "house": "5",
    "heyet-evi": "5",
    "office": "7",
    "ofis": "7",
    "garage": "8",
    "qaraj": "8",
    "land": "9",
    "torpaq": "9",
    "commercial": "10",
    "obyekt": "10",
}

CITY_ALIASES = {
    "baku": "1",
    "baki": "1",
    "ganja": "2",
    "gence": "2",
    "sumqayit": "3",
    "sumgait": "3",
    "xirdalan": "34",
    "lenkeran": "8",
    "lankaran": "8",
    "sheki": "19",
    "seki": "19",
    "qebele": "39",
    "gabala": "39",
    "naxcivan": "130",
    "nakhchivan": "130",
}


class FilterError(ValueError):
    pass


@dataclass
class SearchFilter:
    deal: Optional[str] = None
    city: Optional[str] = None
    category: Optional[str] = None
    rooms: Optional[str] = None
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    area_min: Optional[float] = None
    area_max: Optional[float] = None
    land_min: Optional[float] = None
    land_max: Optional[float] = None
    floor_min: Optional[int] = None
    floor_max: Optional[int] = None
    first_floor: Optional[bool] = None
    last_floor: Optional[bool] = None
    locations: Optional[list[str]] = None
    bill_of_sale: Optional[bool] = None
    repair: Optional[bool] = None
    mortgage: Optional[bool] = None
    agency_id: Optional[str] = None

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "SearchFilter":
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in names and v is not None})

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}

    def to_graphql(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        if self.deal:
            deal = self.deal.lower()
            if deal not in DEALS:
                raise FilterError(f"deal must be one of {', '.join(DEALS)}")
            if deal == "sale":
                out["leased"] = False
            else:
                out["leased"] = True
                if deal == "daily":
                    out["paidDaily"] = True
        if self.city:
            out["cityId"] = resolve(self.city, CITY_ALIASES, "city")
        if self.category:
            out["categoryId"] = resolve(self.category, CATEGORY_ALIASES, "category")
        if self.rooms:
            out["rooms"] = str(self.rooms)
        pairs = (
            ("priceFrom", self.price_min),
            ("priceTo", self.price_max),
            ("areaFrom", self.area_min),
            ("areaTo", self.area_max),
            ("landAreaFrom", self.land_min),
            ("landAreaTo", self.land_max),
            ("floorFrom", self.floor_min),
            ("floorTo", self.floor_max),
        )
        for key, value in pairs:
            if value is not None:
                out[key] = int(value) if float(value).is_integer() else float(value)
        flags = (
            ("floorFirst", self.first_floor),
            ("floorLast", self.last_floor),
            ("hasBillOfSale", self.bill_of_sale),
            ("hasRepair", self.repair),
            ("hasMortgage", self.mortgage),
        )
        for key, value in flags:
            if value is not None:
                out[key] = bool(value)
        if self.locations:
            out["locationIds"] = [str(x) for x in self.locations]
        if self.agency_id:
            if not str(self.agency_id).isdigit():
                raise FilterError("agency id must be numeric")
            out["agencyId"] = str(self.agency_id)
        return out


def resolve(value: str, aliases: dict[str, str], label: str) -> str:
    raw = str(value).strip()
    if raw.isdigit():
        return raw
    key = raw.lower()
    if key in aliases:
        return aliases[key]
    plural = "categories" if label == "category" else label + "s"
    raise FilterError(f"unknown {label} '{value}', use a numeric id (see the '{plural}' command)")


def resolve_sort(value: Optional[str]) -> str:
    key = (value or "newest").lower()
    if key in SORTS:
        return SORTS[key]
    if key.upper() in SORTS.values():
        return key.upper()
    raise FilterError(f"sort must be one of {', '.join(SORTS)}")
