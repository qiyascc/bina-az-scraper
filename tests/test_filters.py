import pytest

from bina_scraper.filters import FilterError, SearchFilter, resolve_sort


def test_empty_filter():
    assert SearchFilter().to_graphql() == {}


def test_full_filter():
    f = SearchFilter(
        deal="sale", city="baku", category="apartment", rooms="2",
        price_min=50000, price_max=150000.5, area_min=40, floor_min=2,
        last_floor=False, locations=["8", 3], bill_of_sale=True, repair=True,
    )
    assert f.to_graphql() == {
        "leased": False,
        "cityId": "1",
        "categoryId": "1",
        "rooms": "2",
        "priceFrom": 50000,
        "priceTo": 150000.5,
        "areaFrom": 40,
        "floorFrom": 2,
        "floorLast": False,
        "hasBillOfSale": True,
        "hasRepair": True,
        "locationIds": ["8", "3"],
    }


def test_daily_rent():
    assert SearchFilter(deal="daily").to_graphql() == {"leased": True, "paidDaily": True}


def test_numeric_ids_pass_through():
    g = SearchFilter(city="34", category="9").to_graphql()
    assert g == {"cityId": "34", "categoryId": "9"}


def test_bad_values():
    with pytest.raises(FilterError):
        SearchFilter(deal="swap").to_graphql()
    with pytest.raises(FilterError):
        SearchFilter(city="atlantis").to_graphql()


def test_from_mapping_ignores_unknown():
    f = SearchFilter.from_mapping({"deal": "rent", "limit": 10, "format": "json", "city": None})
    assert f.to_dict() == {"deal": "rent"}


def test_sort():
    assert resolve_sort(None) == "BUMPED_AT_DESC"
    assert resolve_sort("price-asc") == "PRICE_ASC"
    with pytest.raises(FilterError):
        resolve_sort("random")


def test_agency_filter():
    assert SearchFilter(agency_id="1558", deal="sale").to_graphql() == {"leased": False, "agencyId": "1558"}
    with pytest.raises(FilterError):
        SearchFilter(agency_id="abc").to_graphql()
