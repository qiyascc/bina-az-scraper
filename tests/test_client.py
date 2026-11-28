import pytest

from bina_scraper.client import BinaClient, NotFound
from bina_scraper.filters import SearchFilter


class FakeClient(BinaClient):
    def __init__(self, pages, item=None):
        super().__init__(retries=0)
        self.pages = pages
        self.item = item
        self.calls = []

    def graphql(self, query, variables=None):
        self.calls.append(variables)
        if "item(id" in query:
            return {"item": self.item if variables["id"] != "404" else None}
        page = self.pages[len([c for c in self.calls if "sort" in (c or {})]) - 1]
        return {"itemsConnection": page}


def page(ids, more, cursor="c"):
    return {
        "totalCount": 999,
        "pageInfo": {"hasNextPage": more, "endCursor": cursor},
        "nodes": [{"id": str(i), "path": f"/items/{i}"} for i in ids],
    }


def test_iter_search_paginates_and_limits():
    c = FakeClient([page([1, 2, 3], True, "a"), page([3, 4, 5], True, "b"), page([6], False)])
    ids = [s.id for s in c.iter_search(SearchFilter(deal="sale"), limit=5, page_size=3)]
    assert ids == ["1", "2", "3", "4", "5"]
    assert c.calls[0]["filter"] == {"leased": False}
    assert c.calls[1]["after"] == "a"


def test_iter_search_stops_at_end():
    c = FakeClient([page([1, 2], False)])
    assert [s.id for s in c.iter_search(limit=100)] == ["1", "2"]


def test_get_listing(item):
    c = FakeClient([], item=item)
    assert c.get_listing("https://bina.az/items/6337564").price == 250000.0
    with pytest.raises(NotFound):
        c.get_listing("404")


def test_get_listings_collects_errors(item):
    c = FakeClient([], item=item)
    out = list(c.get_listings(["6337564", "404"], workers=2))
    assert out[0][1] is not None
    assert out[1] == ("404", None, "not found")
