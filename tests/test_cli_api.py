import json

import pytest

from bina_scraper import cli
from bina_scraper.models import Listing, Summary


class Stub:
    def get_listings(self, refs, phones=False, workers=4):
        for r in refs:
            yield r, Listing(id=str(r).split("/")[-1], url=f"https://bina.az/items/{r}", phones=["+994 50 000 00 00"] if phones else []), None

    def get_listing(self, ref, phones=False):
        return next(self.get_listings([ref], phones))[1]

    def iter_search(self, filters=None, sort=None, limit=None):
        for i in range(limit or 3):
            yield Summary(id=str(100 + i), url=f"https://bina.az/items/{100 + i}")

    def search(self, filters=None, sort=None, limit=10):
        return list(self.iter_search(filters, sort, limit))

    def newest_ids(self, limit=10, filters=None):
        return [s.id for s in self.iter_search(filters, limit=limit)]

    def newest(self, limit=10, filters=None, phones=False, workers=4):
        return [x for _, x, _ in self.get_listings(self.newest_ids(limit), phones)]

    def count(self, filters=None):
        if filters is not None:
            filters.to_graphql()
        return 42

    def get_phones(self, ref):
        return ["+994 50 000 00 00"]

    def agency_ids(self, ref, filters=None, sort=None):
        if filters is not None:
            filters.to_graphql()
        return {"id": "1558", "slug": "maison-group", "name": "Maison Group", "items_count": 2}, ["11", "12"]

    def agency_listings(self, ref, filters=None, sort=None, details=True, phones=False, workers=4):
        info, ids = self.agency_ids(ref, filters, sort)
        return info, [x for _, x, _ in self.get_listings(ids, phones)]

    def agencies(self, name=None, limit=None):
        return [{"id": "1558", "slug": "maison-group", "name": "Maison Group", "items_count": 62}]


@pytest.fixture
def stub(monkeypatch):
    s = Stub()
    monkeypatch.setattr(cli, "BinaClient", lambda **kw: s)
    return s


def test_cli_get_single(stub, capsys):
    assert cli.main(["get", "6337564", "-p"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["id"] == "6337564" and data["phones"]


def test_cli_newest_jsonl(stub, capsys):
    assert cli.main(["newest", "-n", "3", "-f", "jsonl", "--deal", "rent"]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 3


def test_cli_search_csv(stub, capsys):
    assert cli.main(["search", "-n", "2", "-f", "csv"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith("id,url") and len(out) == 3


def test_cli_count_and_ids(stub, capsys):
    cli.main(["count", "--city", "baku"])
    cli.main(["ids", "-n", "2"])
    assert capsys.readouterr().out.split() == ["42", "100", "101"]


def test_cli_bad_filter(stub, capsys):
    assert cli.main(["count", "--city", "atlantis"]) == 2


def test_api(monkeypatch):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from bina_scraper import api

    monkeypatch.setattr(api, "client", Stub())
    monkeypatch.setenv("BINA_API_KEY", "k")
    c = TestClient(api.app)
    assert c.get("/health").json()["status"] == "ok"
    assert c.get("/newest").status_code == 401
    h = {"X-API-Key": "k"}
    assert c.get("/listings/6337564", headers=h).json()["id"] == "6337564"
    assert c.get("/listing", params={"url": "https://bina.az/items/77"}, headers=h).json()["id"] == "77"
    assert c.get("/newest", params={"limit": 4}, headers=h).json()["count"] == 4
    assert c.get("/newest/ids", params={"limit": 2}, headers=h).json()["ids"] == ["100", "101"]
    assert c.get("/count", params={"deal": "sale"}, headers=h).json()["count"] == 42
    assert c.get("/phones/1", headers=h).json()["phones"]
    r = c.post("/listings", json={"refs": ["1", "2"]}, headers=h).json()
    assert r["count"] == 2
    assert c.get("/count", params={"deal": "swap"}, headers=h).status_code == 422
    r = c.get("/agency", params={"ref": "https://bina.az/agentlikler/maison-group"}, headers=h).json()
    assert r["agency"]["id"] == "1558" and r["count"] == 2 and r["ids"] == ["11", "12"]
    assert c.get("/agencies/maison-group", params={"deal": "rent"}, headers=h).json()["count"] == 2
    r = c.get("/agencies/maison-group/listings", headers=h).json()
    assert [i["id"] for i in r["items"]] == ["11", "12"]
    assert c.get("/agencies", headers=h).json()["items"][0]["slug"] == "maison-group"


def test_cli_agency(stub, capsys):
    assert cli.main(["agency", "maison-group", "--ids"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["count"] == 2 and data["ids"] == ["11", "12"]
    assert cli.main(["agency", "maison-group", "-d", "-f", "jsonl"]) == 0
    assert len(capsys.readouterr().out.strip().splitlines()) == 2
