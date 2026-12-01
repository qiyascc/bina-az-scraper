from __future__ import annotations

import logging
import os
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Iterator, Optional

import requests

from .filters import SearchFilter, resolve_sort
from .models import Listing, Summary
from .parser import BASE_URL, extract_agency, extract_id, normalize_phone, parse_item, parse_summary

log = logging.getLogger("bina_scraper")

GRAPHQL_URL = f"{BASE_URL}/graphql"
SITEMAP_INDEX = "https://bina.azstatic.com/uploads/sitemaps/sitemap_items.xml"
PAGE_SIZE = 50

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

DETAIL_FIELDS = (
    "id path state description contactName contactTypeName"
    " rooms floor floors views updatedAt isPaidDaily isLeased"
    " hasBillOfSale hasRepair hasMortgage hasInternalLoan"
    " latitude longitude address"
    " area{ value units } landArea{ value units }"
    " price{ total currency perAre }"
    " city{ id name slug } location{ id fullName path }"
    " nearestLocations{ ... on Location { id fullName path } }"
    " category{ id name } breadcrumbs{ name path }"
    " company{ id name }"
    " metaTags{ name content } photos{ full }"
)

SUMMARY_FIELDS = (
    "id path rooms floor floors updatedAt isPaidDaily isLeased"
    " hasBillOfSale hasRepair hasMortgage"
    " area{ value units } price{ total currency }"
    " city{ id name } location{ id fullName } company{ name }"
)

DETAIL_QUERY = "query($id: ID!){ item(id: $id){ " + DETAIL_FIELDS + " } }"

SEARCH_QUERY = (
    "query($sort: ItemConnectionSort!, $first: Int, $after: String, $filter: ItemFilter){"
    " itemsConnection(sort: $sort, first: $first, after: $after, filter: $filter){"
    " totalCount pageInfo{ hasNextPage endCursor } nodes{ " + SUMMARY_FIELDS + " } } }"
)

COUNT_QUERY = (
    "query($filter: ItemFilter){"
    " itemsConnection(sort: BUMPED_AT_DESC, first: 1, filter: $filter){ totalCount } }"
)

AGENCY_FIELDS = (
    "id name description viewsCount contactAddress schedule phonesMasked"
    " latitude longitude logoUrl coverUrl itemsCount path"
    " city{ id name } itemCategories{ id pluralName slug }"
)

AGENCY_BY_SLUG = "query($slug: String!){ agency(slug: $slug){ " + AGENCY_FIELDS + " } }"
AGENCY_BY_ID = "query($id: ID!){ agency(id: $id){ " + AGENCY_FIELDS + " } }"

AGENCIES_QUERY = (
    "query($first: Int, $after: String, $name: String){"
    " agencies(first: $first, after: $after, name: $name){"
    " totalCount pageInfo{ hasNextPage endCursor } nodes{ id name itemsCount path } } }"
)

RETRY_STATUS = {403, 408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 524}


def parse_agency(node: dict) -> dict:
    path = node.get("path") or ""
    out = {
        "id": str(node.get("id") or ""),
        "slug": path.rstrip("/").rsplit("/", 1)[-1] if path else "",
        "name": node.get("name") or "",
        "url": BASE_URL + path if path else "",
        "items_count": node.get("itemsCount"),
    }
    extra = {
        "description": node.get("description"),
        "address": node.get("contactAddress"),
        "schedule": node.get("schedule"),
        "phones_masked": node.get("phonesMasked"),
        "views": node.get("viewsCount"),
        "latitude": node.get("latitude"),
        "longitude": node.get("longitude"),
        "logo_url": node.get("logoUrl"),
        "cover_url": node.get("coverUrl"),
        "city": (node.get("city") or {}).get("name"),
        "categories": [c.get("pluralName") for c in node.get("itemCategories") or [] if c.get("pluralName")] or None,
    }
    out.update({k: v for k, v in extra.items() if v is not None})
    return out


class BinaError(Exception):
    pass


class NotFound(BinaError):
    pass


class BinaClient:
    def __init__(
        self,
        proxy: Optional[str] = None,
        timeout: float = 30.0,
        retries: int = 3,
        delay: float = 0.0,
        user_agent: Optional[str] = None,
        verify: Any = True,
    ):
        self.proxy = proxy or os.environ.get("BINA_PROXY") or None
        self.timeout = timeout
        self.retries = max(0, retries)
        self.delay = max(0.0, delay)
        self.user_agent = user_agent or os.environ.get("BINA_USER_AGENT") or USER_AGENT
        self.verify = verify
        self._local = threading.local()
        self._throttle_lock = threading.Lock()
        self._last_request = 0.0

    @property
    def session(self) -> requests.Session:
        s = getattr(self._local, "session", None)
        if s is None:
            s = requests.Session()
            s.headers.update({
                "User-Agent": self.user_agent,
                "Accept-Language": "az,en;q=0.8,ru;q=0.6",
            })
            if self.proxy:
                s.proxies.update({"http": self.proxy, "https": self.proxy})
            s.verify = self.verify
            self._local.session = s
        return s

    def _throttle(self) -> None:
        if not self.delay:
            return
        with self._throttle_lock:
            wait = self._last_request + self.delay - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._last_request = time.monotonic()

    def _request(self, method: str, url: str, **kwargs) -> requests.Response:
        last: Optional[str] = None
        for attempt in range(self.retries + 1):
            self._throttle()
            try:
                resp = self.session.request(method, url, timeout=self.timeout, **kwargs)
            except requests.RequestException as exc:
                last = f"{type(exc).__name__}: {exc}"
            else:
                if resp.status_code in (404, 410):
                    raise NotFound(url)
                if resp.status_code not in RETRY_STATUS:
                    return resp
                last = f"HTTP {resp.status_code}"
            if attempt < self.retries:
                pause = min(30.0, 1.5 * (2 ** attempt)) + random.uniform(0, 0.5)
                log.debug("retry %s %s in %.1fs (%s)", method, url, pause, last)
                time.sleep(pause)
        raise BinaError(f"{method} {url} failed: {last}")

    def graphql(self, query: str, variables: Optional[dict] = None) -> dict:
        resp = self._request(
            "POST",
            GRAPHQL_URL,
            json={"query": query, "variables": variables or {}},
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Origin": BASE_URL,
                "Referer": BASE_URL + "/items/new",
            },
        )
        try:
            payload = resp.json()
        except ValueError as exc:
            raise BinaError(f"graphql returned non JSON (HTTP {resp.status_code})") from exc
        if payload.get("errors") and not payload.get("data"):
            raise BinaError("graphql error: " + "; ".join(e.get("message", "") for e in payload["errors"]))
        return payload.get("data") or {}

    def raw_item(self, ref: Any) -> dict:
        lid = extract_id(ref)
        if not lid:
            raise BinaError(f"cannot read a bina.az listing id from '{ref}'")
        item = self.graphql(DETAIL_QUERY, {"id": lid}).get("item")
        if not item:
            raise NotFound(lid)
        return item

    def get_listing(self, ref: Any, phones: bool = False) -> Listing:
        listing = parse_item(self.raw_item(ref))
        if listing is None:
            raise NotFound(str(ref))
        if phones:
            listing.phones = self.get_phones(listing.id)
        return listing

    def get_listings(
        self,
        refs: list[Any],
        phones: bool = False,
        workers: int = 4,
        skip_errors: bool = True,
    ) -> Iterator[tuple[str, Optional[Listing], Optional[str]]]:
        def one(ref):
            try:
                return str(ref), self.get_listing(ref, phones=phones), None
            except NotFound:
                return str(ref), None, "not found"
            except BinaError as exc:
                if not skip_errors:
                    raise
                return str(ref), None, str(exc)

        if workers <= 1 or len(refs) <= 1:
            for ref in refs:
                yield one(ref)
            return
        with ThreadPoolExecutor(max_workers=workers) as pool:
            yield from pool.map(one, refs)

    def get_phones(self, ref: Any) -> list[str]:
        lid = extract_id(ref)
        if not lid:
            raise BinaError(f"cannot read a bina.az listing id from '{ref}'")
        try:
            resp = self._request(
                "GET",
                f"{BASE_URL}/items/{lid}/phones",
                params={"react": "true"},
                headers={
                    "Accept": "application/json",
                    "X-Requested-With": "XMLHttpRequest",
                    "Referer": f"{BASE_URL}/items/{lid}",
                },
            )
        except NotFound:
            return []
        try:
            payload = resp.json()
        except ValueError:
            raise BinaError(f"phones endpoint returned non JSON (HTTP {resp.status_code})")
        phones = payload.get("phones") if isinstance(payload, dict) else None
        if not isinstance(phones, list):
            return []
        return [normalize_phone(str(p)) for p in phones if p]

    def iter_search(
        self,
        filters: Optional[SearchFilter] = None,
        sort: Optional[str] = None,
        limit: Optional[int] = None,
        page_size: int = PAGE_SIZE,
    ) -> Iterator[Summary]:
        variables: dict[str, Any] = {
            "sort": resolve_sort(sort),
            "first": max(1, min(page_size, PAGE_SIZE)),
            "after": None,
            "filter": (filters or SearchFilter()).to_graphql() or None,
        }
        produced = 0
        seen: set[str] = set()
        while True:
            if limit is not None:
                variables["first"] = max(1, min(variables["first"], limit - produced))
            conn = self.graphql(SEARCH_QUERY, variables).get("itemsConnection") or {}
            nodes = conn.get("nodes") or []
            for node in nodes:
                summary = parse_summary(node)
                if summary is None or summary.id in seen:
                    continue
                seen.add(summary.id)
                yield summary
                produced += 1
                if limit is not None and produced >= limit:
                    return
            info = conn.get("pageInfo") or {}
            if not nodes or not info.get("hasNextPage") or not info.get("endCursor"):
                return
            variables["after"] = info["endCursor"]

    def search(self, filters: Optional[SearchFilter] = None, sort: Optional[str] = None, limit: int = 10) -> list[Summary]:
        return list(self.iter_search(filters, sort=sort, limit=limit))

    def newest_ids(self, limit: int = 10, filters: Optional[SearchFilter] = None) -> list[str]:
        return [s.id for s in self.iter_search(filters, sort="newest", limit=limit)]

    def newest(
        self,
        limit: int = 10,
        filters: Optional[SearchFilter] = None,
        phones: bool = False,
        workers: int = 4,
    ) -> list[Listing]:
        ids = self.newest_ids(limit, filters)
        return [item for _, item, _ in self.get_listings(ids, phones=phones, workers=workers) if item]

    def count(self, filters: Optional[SearchFilter] = None) -> int:
        variables = {"filter": (filters or SearchFilter()).to_graphql() or None}
        conn = self.graphql(COUNT_QUERY, variables).get("itemsConnection") or {}
        return int(conn.get("totalCount") or 0)

    def agency(self, ref: Any) -> dict:
        text = str(ref or "").strip()
        if text.isdigit():
            node = self.graphql(AGENCY_BY_ID, {"id": text}).get("agency")
        else:
            slug = extract_agency(text)
            if not slug:
                raise BinaError(f"cannot read a bina.az agency from '{ref}'")
            node = self.graphql(AGENCY_BY_SLUG, {"slug": slug}).get("agency")
        if not node:
            raise NotFound(text)
        return parse_agency(node)

    def agency_ids(self, ref: Any, filters: Optional[SearchFilter] = None, sort: Optional[str] = None) -> tuple[dict, list[str]]:
        info = self.agency(ref)
        f = SearchFilter.from_mapping({**(filters or SearchFilter()).to_dict(), "agency_id": info["id"]})
        ids = [s.id for s in self.iter_search(f, sort=sort)]
        return info, ids

    def agency_listings(
        self,
        ref: Any,
        filters: Optional[SearchFilter] = None,
        sort: Optional[str] = None,
        details: bool = True,
        phones: bool = False,
        workers: int = 4,
    ) -> tuple[dict, list[Any]]:
        info = self.agency(ref)
        f = SearchFilter.from_mapping({**(filters or SearchFilter()).to_dict(), "agency_id": info["id"]})
        rows = list(self.iter_search(f, sort=sort))
        if not details:
            return info, rows
        ids = [r.id for r in rows]
        return info, [item for _, item, _ in self.get_listings(ids, phones=phones, workers=workers) if item]

    def agencies(self, name: Optional[str] = None, limit: Optional[int] = None) -> list[dict]:
        out: list[dict] = []
        variables: dict[str, Any] = {"first": 100, "after": None, "name": name or None}
        while True:
            conn = self.graphql(AGENCIES_QUERY, variables).get("agencies") or {}
            for node in conn.get("nodes") or []:
                out.append(parse_agency(node))
                if limit is not None and len(out) >= limit:
                    return out
            info = conn.get("pageInfo") or {}
            if not conn.get("nodes") or not info.get("hasNextPage") or not info.get("endCursor"):
                return out
            variables["after"] = info["endCursor"]

    def cities(self) -> list[dict]:
        return self.graphql("{ cities{ id name } }").get("cities") or []

    def categories(self) -> list[dict]:
        return self.graphql("{ categories{ id name } }").get("categories") or []

    def locations(self, city_slug: Optional[str] = None) -> list[dict]:
        rows = self.graphql("{ locations{ id name fullName path } }").get("locations") or []
        if city_slug:
            prefix = "/" + city_slug.strip("/").lower() + "/"
            rows = [r for r in rows if (r.get("path") or "").lower().startswith(prefix)]
        return rows

    def sitemap_ids(self) -> list[str]:
        index = self._request("GET", SITEMAP_INDEX).text
        children = re.findall(r"<loc>\s*([^<]+?sitemap_items\d+\.xml)\s*</loc>", index)
        ids: set[int] = set()
        for child in children:
            try:
                text = self._request("GET", child.strip()).text
            except BinaError as exc:
                log.warning("sitemap child failed: %s", exc)
                continue
            ids.update(int(m) for m in re.findall(r"bina\.az/items/(\d+)", text))
        return [str(i) for i in sorted(ids, reverse=True)]

    def watch(
        self,
        interval: float = 60.0,
        filters: Optional[SearchFilter] = None,
        batch: int = 50,
        details: bool = True,
        phones: bool = False,
        workers: int = 4,
        include_existing: bool = False,
    ) -> Iterator[Any]:
        seen: set[str] = set()
        first = True
        while True:
            try:
                ids = self.newest_ids(batch, filters)
            except BinaError as exc:
                log.warning("watch poll failed: %s", exc)
                ids = []
            fresh = [i for i in ids if i not in seen]
            seen.update(fresh)
            if first and not include_existing:
                fresh = []
            first = False
            if fresh:
                if details:
                    for _, item, _ in self.get_listings(fresh, phones=phones, workers=workers):
                        if item:
                            yield item
                else:
                    yield from fresh
            time.sleep(interval)
