from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass
class Location:
    kind: str
    name: str
    id: Optional[str] = None
    path: Optional[str] = None


@dataclass
class Listing:
    id: str
    url: str
    title: str = ""
    description: str = ""
    deal_type: str = "unknown"
    is_daily_rent: bool = False
    category: str = ""
    category_id: Optional[str] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    price_per_unit: Optional[float] = None
    rooms: Optional[int] = None
    area: Optional[float] = None
    area_units: Optional[str] = None
    land_area: Optional[float] = None
    land_area_units: Optional[str] = None
    floor: Optional[int] = None
    floors_total: Optional[int] = None
    city: str = ""
    city_id: Optional[str] = None
    district: str = ""
    settlement: str = ""
    metro: str = ""
    address: str = ""
    locations: list[Location] = field(default_factory=list)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    has_bill_of_sale: Optional[bool] = None
    has_repair: Optional[bool] = None
    has_mortgage: Optional[bool] = None
    has_internal_loan: Optional[bool] = None
    seller_name: str = ""
    seller_type: str = "unknown"
    company: str = ""
    phones: list[str] = field(default_factory=list)
    views: Optional[int] = None
    updated_at: Optional[str] = None
    state: str = ""
    images: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Summary:
    id: str
    url: str
    deal_type: str = "unknown"
    is_daily_rent: bool = False
    price: Optional[float] = None
    currency: Optional[str] = None
    rooms: Optional[int] = None
    area: Optional[float] = None
    area_units: Optional[str] = None
    floor: Optional[int] = None
    floors_total: Optional[int] = None
    city: str = ""
    location: str = ""
    has_bill_of_sale: Optional[bool] = None
    has_repair: Optional[bool] = None
    has_mortgage: Optional[bool] = None
    company: str = ""
    updated_at: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
