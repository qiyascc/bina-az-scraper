import pytest

ITEM = {
    "id": "6337564",
    "path": "/items/6337564",
    "state": "PUBLISHED",
    "description": "Satilir   menzil\n\ntemirli",
    "contactName": "Elvin",
    "contactTypeName": "vasitəçi (agent)",
    "rooms": 3,
    "floor": 5,
    "floors": 16,
    "views": "1 234",
    "updatedAt": "2026-11-20T10:15:00+04:00",
    "isPaidDaily": False,
    "isLeased": False,
    "hasBillOfSale": True,
    "hasRepair": True,
    "hasMortgage": False,
    "hasInternalLoan": False,
    "latitude": "40.4093",
    "longitude": "49.8671",
    "address": "Azadliq prospekti 12",
    "area": {"value": 120.5, "units": "m²"},
    "landArea": None,
    "price": {"total": 250000, "currency": "AZN", "perAre": None},
    "city": {"id": "1", "name": "Bakı", "slug": "baki"},
    "location": {"id": "8", "fullName": "28 May m.", "path": "/baki/metro/28-may"},
    "nearestLocations": [
        {"id": "3", "fullName": "Nəsimi r.", "path": "/baki/nesimi"},
        {"id": "123", "fullName": "1-ci mikrorayon q.", "path": "/baki/nesimi/1-ci-mikrorayon"},
        {"id": "8", "fullName": "28 May m.", "path": "/baki/metro/28-may"},
    ],
    "category": {"id": "1", "name": "Mənzil"},
    "breadcrumbs": [{"name": "Satış", "path": "/alqi-satqi/menziller"}],
    "company": {"id": "9", "name": "Elit Emlak"},
    "metaTags": [{"name": "title", "content": "3 otaqlı yeni tikili, 120 m², Bakı, Azərbaycan (6337564)"}],
    "photos": [{"full": "https://bina.azstatic.com/a.jpg"}, {"full": None}, {"full": "https://bina.azstatic.com/b.jpg"}],
}

NODE = {
    "id": "6662858",
    "path": "/items/6662858",
    "rooms": 2,
    "floor": 8,
    "floors": 18,
    "updatedAt": "2026-11-28T15:07:05+04:00",
    "isPaidDaily": None,
    "isLeased": True,
    "hasBillOfSale": False,
    "hasRepair": True,
    "hasMortgage": False,
    "area": {"value": 70.0, "units": "m²"},
    "price": {"total": 900, "currency": "AZN"},
    "city": {"id": "1", "name": "Bakı"},
    "location": {"id": "34", "fullName": "Elmlər Akademiyası m."},
    "company": None,
}


@pytest.fixture
def item():
    import copy
    return copy.deepcopy(ITEM)


@pytest.fixture
def node():
    import copy
    return copy.deepcopy(NODE)
