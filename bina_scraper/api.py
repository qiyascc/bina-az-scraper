from __future__ import annotations

import os
from typing import Literal, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from . import __version__
from .client import BinaClient, BinaError, NotFound
from .filters import FilterError, SearchFilter

app = FastAPI(
    title="bina.az scraper API",
    version=__version__,
    description="REST API for bina.az listings: details by link or id, newest ads, search, agencies, phones.",
)

client = BinaClient(
    proxy=os.environ.get("BINA_PROXY") or None,
    timeout=float(os.environ.get("BINA_TIMEOUT", "30")),
    retries=int(os.environ.get("BINA_RETRIES", "3")),
    delay=float(os.environ.get("BINA_DELAY", "0")),
)

MAX_LIMIT = int(os.environ.get("BINA_MAX_LIMIT", "500"))
WORKERS = int(os.environ.get("BINA_WORKERS", "4"))


def check_key(x_api_key: Optional[str] = Header(default=None)) -> None:
    expected = os.environ.get("BINA_API_KEY")
    if expected and x_api_key != expected:
        raise HTTPException(status_code=401, detail="invalid or missing X-API-Key")


def filters(
    deal: Optional[Literal["sale", "rent", "daily"]] = None,
    city: Optional[str] = None,
    category: Optional[str] = None,
    rooms: Optional[str] = None,
    price_min: Optional[float] = None,
    price_max: Optional[float] = None,
    area_min: Optional[float] = None,
    area_max: Optional[float] = None,
    land_min: Optional[float] = None,
    land_max: Optional[float] = None,
    floor_min: Optional[int] = None,
    floor_max: Optional[int] = None,
    first_floor: Optional[bool] = None,
    last_floor: Optional[bool] = None,
    location: Optional[list[str]] = Query(default=None),
    bill_of_sale: Optional[bool] = None,
    repair: Optional[bool] = None,
    mortgage: Optional[bool] = None,
) -> SearchFilter:
    return SearchFilter(
        deal=deal, city=city, category=category, rooms=rooms,
        price_min=price_min, price_max=price_max, area_min=area_min, area_max=area_max,
        land_min=land_min, land_max=land_max, floor_min=floor_min, floor_max=floor_max,
        first_floor=first_floor, last_floor=last_floor, locations=location,
        bill_of_sale=bill_of_sale, repair=repair, mortgage=mortgage,
    )


async def call(fn, *args, **kwargs):
    try:
        return await run_in_threadpool(fn, *args, **kwargs)
    except FilterError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except NotFound as exc:
        raise HTTPException(status_code=404, detail=f"not found: {exc}")
    except BinaError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


class BatchRequest(BaseModel):
    refs: list[str] = Field(..., description="bina.az links or listing ids", max_length=2000)
    phones: bool = False


router_deps = [Depends(check_key)]


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok", "version": __version__}


@app.get("/listings/{listing_id}", tags=["listings"], dependencies=router_deps)
async def get_listing(listing_id: str, phones: bool = False, raw: bool = False):
    if raw:
        return await call(client.raw_item, listing_id)
    item = await call(client.get_listing, listing_id, phones)
    return item.to_dict()


@app.get("/listing", tags=["listings"], dependencies=router_deps)
async def get_listing_by_url(url: str = Query(..., description="bina.az link or id"), phones: bool = False):
    item = await call(client.get_listing, url, phones)
    return item.to_dict()


@app.post("/listings", tags=["listings"], dependencies=router_deps)
async def get_many(body: BatchRequest):
    def run():
        ok, errors = [], []
        for ref, item, err in client.get_listings(body.refs, phones=body.phones, workers=WORKERS):
            if item:
                ok.append(item.to_dict())
            else:
                errors.append({"ref": ref, "error": err})
        return {"count": len(ok), "items": ok, "errors": errors}

    return await call(run)


@app.get("/newest", tags=["listings"], dependencies=router_deps)
async def newest(
    limit: int = Query(10, ge=1),
    details: bool = True,
    phones: bool = False,
    f: SearchFilter = Depends(filters),
):
    limit = min(limit, MAX_LIMIT)
    if not details:
        rows = await call(client.search, f, "newest", limit)
        return {"count": len(rows), "items": [r.to_dict() for r in rows]}
    rows = await call(client.newest, limit, f, phones, WORKERS)
    return {"count": len(rows), "items": [r.to_dict() for r in rows]}


@app.get("/newest/ids", tags=["listings"], dependencies=router_deps)
async def newest_ids(limit: int = Query(10, ge=1), f: SearchFilter = Depends(filters)):
    ids = await call(client.newest_ids, min(limit, MAX_LIMIT), f)
    return {"count": len(ids), "ids": ids}


@app.get("/search", tags=["listings"], dependencies=router_deps)
async def search(
    limit: int = Query(50, ge=1),
    sort: Literal["newest", "price-asc", "price-desc", "area-asc", "area-desc"] = "newest",
    details: bool = False,
    phones: bool = False,
    f: SearchFilter = Depends(filters),
):
    limit = min(limit, MAX_LIMIT)
    rows = await call(client.search, f, sort, limit)
    if not details:
        return {"count": len(rows), "items": [r.to_dict() for r in rows]}

    def run():
        ids = [r.id for r in rows]
        return [i.to_dict() for _, i, _ in client.get_listings(ids, phones=phones, workers=WORKERS) if i]

    items = await call(run)
    return {"count": len(items), "items": items}


@app.get("/count", tags=["listings"], dependencies=router_deps)
async def count(f: SearchFilter = Depends(filters)):
    return {"count": await call(client.count, f), "filters": f.to_dict()}


@app.get("/phones/{listing_id}", tags=["phones"], dependencies=router_deps)
async def phones(listing_id: str):
    return {"id": listing_id, "phones": await call(client.get_phones, listing_id)}


@app.get("/cities", tags=["reference"], dependencies=router_deps)
async def cities():
    return await call(client.cities)


@app.get("/categories", tags=["reference"], dependencies=router_deps)
async def categories():
    return await call(client.categories)


@app.get("/locations", tags=["reference"], dependencies=router_deps)
async def locations(city_slug: Optional[str] = None):
    return await call(client.locations, city_slug)


def agency_payload(info: dict, ids: list[str]) -> dict:
    return {"agency": info, "count": len(ids), "ids": ids}


@app.get("/agencies", tags=["agencies"], dependencies=router_deps)
async def agencies(name: Optional[str] = None, limit: Optional[int] = Query(None, ge=1)):
    rows = await call(client.agencies, name, limit)
    return {"count": len(rows), "items": rows}


@app.get("/agency", tags=["agencies"], dependencies=router_deps)
async def agency_by_ref(
    ref: str = Query(..., description="agency link, slug or id, for example https://bina.az/agentlikler/maison-group or maison-group"),
    sort: Literal["newest", "price-asc", "price-desc", "area-asc", "area-desc"] = "newest",
    f: SearchFilter = Depends(filters),
):
    info, ids = await call(client.agency_ids, ref, f, sort)
    return agency_payload(info, ids)


@app.get("/agencies/{ref}", tags=["agencies"], dependencies=router_deps)
async def agency_ids(
    ref: str,
    sort: Literal["newest", "price-asc", "price-desc", "area-asc", "area-desc"] = "newest",
    f: SearchFilter = Depends(filters),
):
    info, ids = await call(client.agency_ids, ref, f, sort)
    return agency_payload(info, ids)


@app.get("/agencies/{ref}/listings", tags=["agencies"], dependencies=router_deps)
async def agency_listings(
    ref: str,
    details: bool = True,
    phones: bool = False,
    sort: Literal["newest", "price-asc", "price-desc", "area-asc", "area-desc"] = "newest",
    f: SearchFilter = Depends(filters),
):
    info, rows = await call(client.agency_listings, ref, f, sort, details, phones, WORKERS)
    return {"agency": info, "count": len(rows), "items": [r.to_dict() for r in rows]}
