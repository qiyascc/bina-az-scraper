from __future__ import annotations

import argparse
import logging
import os
import sys
from contextlib import contextmanager
from typing import Optional

from . import __version__
from .client import BinaClient, BinaError, NotFound
from .export import FORMATS, Writer
from .filters import DEALS, SORTS, FilterError, SearchFilter


def _bool(value: str) -> bool:
    v = value.strip().lower()
    if v in ("1", "true", "yes", "y", "on", "var", "he"):
        return True
    if v in ("0", "false", "no", "n", "off", "yox", "yoxdur"):
        return False
    raise argparse.ArgumentTypeError("expected yes or no")


def add_output_args(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("output")
    g.add_argument("-f", "--format", choices=FORMATS, default="json", help="output format (default: json)")
    g.add_argument("-o", "--output", metavar="FILE", help="write to FILE instead of stdout")
    g.add_argument("--compact", action="store_true", help="single line JSON")


def add_filter_args(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("filters")
    g.add_argument("--deal", choices=DEALS, help="sale, rent or daily rent")
    g.add_argument("--city", help="city id or alias (baku, ganja, sumqayit, xirdalan, lankaran, sheki, gabala, nakhchivan)")
    g.add_argument("--category", help="category id or alias (apartment, house, office, garage, land, commercial)")
    g.add_argument("--rooms", help="room count, for example 2 or 5+")
    g.add_argument("--price-min", type=float)
    g.add_argument("--price-max", type=float)
    g.add_argument("--area-min", type=float)
    g.add_argument("--area-max", type=float)
    g.add_argument("--land-min", type=float, help="land area from (sot)")
    g.add_argument("--land-max", type=float, help="land area to (sot)")
    g.add_argument("--floor-min", type=int)
    g.add_argument("--floor-max", type=int)
    g.add_argument("--first-floor", type=_bool, metavar="yes|no")
    g.add_argument("--last-floor", type=_bool, metavar="yes|no")
    g.add_argument("--location", action="append", dest="locations", metavar="ID", help="location id, repeatable")
    g.add_argument("--bill-of-sale", type=_bool, metavar="yes|no", help="has kupcha (cixaris)")
    g.add_argument("--repair", type=_bool, metavar="yes|no", help="renovated")
    g.add_argument("--mortgage", type=_bool, metavar="yes|no", help="mortgage available")


def filters_from(args: argparse.Namespace) -> SearchFilter:
    return SearchFilter.from_mapping(vars(args))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bina-scraper",
        description="bina.az scraper: listings, newest ads, search, phones, CLI and REST API.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--proxy", help="HTTP(S) proxy URL, also read from BINA_PROXY")
    parser.add_argument("--timeout", type=float, default=30.0, help="request timeout in seconds (default: 30)")
    parser.add_argument("--retries", type=int, default=3, help="retries on 403, 429 and 5xx (default: 3)")
    parser.add_argument("--delay", type=float, default=0.0, help="minimum seconds between requests")
    parser.add_argument("-v", "--verbose", action="count", default=0, help="more logging (-vv for debug)")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True

    p = sub.add_parser("get", help="scrape one or more listings by bina.az link or id")
    p.add_argument("refs", nargs="*", metavar="LINK_OR_ID")
    p.add_argument("-i", "--input", metavar="FILE", help="read links or ids from FILE (one per line, - for stdin)")
    p.add_argument("-p", "--phones", action="store_true", help="also fetch phone numbers")
    p.add_argument("-w", "--workers", type=int, default=4, help="parallel requests (default: 4)")
    p.add_argument("--raw", action="store_true", help="print the raw bina.az API object")
    add_output_args(p)

    p = sub.add_parser("newest", help="the newest N listings with full details")
    p.add_argument("-n", "--limit", type=int, default=10, help="how many listings (default: 10)")
    p.add_argument("-p", "--phones", action="store_true", help="also fetch phone numbers")
    p.add_argument("-w", "--workers", type=int, default=4)
    p.add_argument("--summary", action="store_true", help="fast mode, summary fields only (no detail request)")
    add_filter_args(p)
    add_output_args(p)

    p = sub.add_parser("search", help="search listings with filters and sorting")
    p.add_argument("-n", "--limit", type=int, default=50, help="max results (default: 50)")
    p.add_argument("-s", "--sort", choices=list(SORTS), default="newest")
    p.add_argument("-d", "--details", action="store_true", help="fetch full details for each result")
    p.add_argument("-p", "--phones", action="store_true", help="with --details, also fetch phones")
    p.add_argument("-w", "--workers", type=int, default=4)
    add_filter_args(p)
    add_output_args(p)

    p = sub.add_parser("ids", help="print only listing ids (newest first)")
    p.add_argument("-n", "--limit", type=int, default=10)
    p.add_argument("-s", "--sort", choices=list(SORTS), default="newest")
    add_filter_args(p)

    p = sub.add_parser("count", help="number of active listings matching the filters")
    add_filter_args(p)

    p = sub.add_parser("phones", help="phone numbers of one or more listings")
    p.add_argument("refs", nargs="+", metavar="LINK_OR_ID")
    add_output_args(p)

    p = sub.add_parser("agency", help="all listings of an agency, by link, slug or id")
    p.add_argument("ref", metavar="LINK_SLUG_OR_ID", help="for example https://bina.az/agentlikler/maison-group or maison-group")
    p.add_argument("--ids", action="store_true", help="print agency info, count and listing ids as one JSON object")
    p.add_argument("-d", "--details", action="store_true", help="fetch full details for each listing")
    p.add_argument("-p", "--phones", action="store_true", help="with --details, also fetch phones")
    p.add_argument("-s", "--sort", choices=list(SORTS), default="newest")
    p.add_argument("-w", "--workers", type=int, default=4)
    add_filter_args(p)
    add_output_args(p)

    p = sub.add_parser("agencies", help="list agencies (id, name, listing count, link)")
    p.add_argument("--name", help="filter by agency name")
    p.add_argument("-n", "--limit", type=int)
    add_output_args(p)

    p = sub.add_parser("cities", help="city ids and names")
    add_output_args(p)
    p = sub.add_parser("categories", help="category ids and names")
    add_output_args(p)
    p = sub.add_parser("locations", help="district, settlement and metro ids")
    p.add_argument("--city-slug", help="only locations under this city slug, for example baki")
    add_output_args(p)

    p = sub.add_parser("sitemap", help="every active listing id from the bina.az sitemap")
    p.add_argument("-n", "--limit", type=int, help="stop after N ids")

    p = sub.add_parser("watch", help="poll for new listings and stream them as JSON lines")
    p.add_argument("-i", "--interval", type=float, default=60.0, help="seconds between polls (default: 60)")
    p.add_argument("-b", "--batch", type=int, default=50, help="newest ids checked per poll (default: 50)")
    p.add_argument("--ids-only", action="store_true", help="emit ids instead of full listings")
    p.add_argument("--include-existing", action="store_true", help="also emit what is already there on start")
    p.add_argument("-p", "--phones", action="store_true")
    p.add_argument("-w", "--workers", type=int, default=4)
    add_filter_args(p)

    p = sub.add_parser("serve", help="run the REST API server")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--reload", action="store_true")
    return parser


@contextmanager
def open_writer(args: argparse.Namespace, single: bool = False):
    stream = open(args.output, "w", encoding="utf-8", newline="") if getattr(args, "output", None) else sys.stdout
    writer = Writer(stream, getattr(args, "format", "jsonl"), pretty=not getattr(args, "compact", False))
    try:
        yield writer
    finally:
        writer.close(single=single)
        if stream is not sys.stdout:
            stream.close()


def read_refs(args: argparse.Namespace) -> list[str]:
    refs = list(args.refs or [])
    if args.input:
        stream = sys.stdin if args.input == "-" else open(args.input, encoding="utf-8")
        with stream:
            refs += [line.strip() for line in stream if line.strip() and not line.startswith("#")]
    return refs


def cmd_get(client: BinaClient, args) -> int:
    refs = read_refs(args)
    if not refs:
        print("error: give at least one bina.az link or id", file=sys.stderr)
        return 2
    failed = 0
    with open_writer(args, single=len(refs) == 1) as w:
        if args.raw:
            for ref in refs:
                try:
                    w.write(client.raw_item(ref))
                except BinaError as exc:
                    failed += 1
                    print(f"{ref}: {exc}", file=sys.stderr)
        else:
            for ref, item, err in client.get_listings(refs, phones=args.phones, workers=args.workers):
                if item:
                    w.write(item)
                else:
                    failed += 1
                    print(f"{ref}: {err}", file=sys.stderr)
    return 1 if failed and failed == len(refs) else 0


def cmd_newest(client: BinaClient, args) -> int:
    filters = filters_from(args)
    with open_writer(args) as w:
        if args.summary:
            w.write_all(client.iter_search(filters, sort="newest", limit=args.limit))
        else:
            ids = client.newest_ids(args.limit, filters)
            for ref, item, err in client.get_listings(ids, phones=args.phones, workers=args.workers):
                if item:
                    w.write(item)
                else:
                    print(f"{ref}: {err}", file=sys.stderr)
    return 0


def cmd_search(client: BinaClient, args) -> int:
    filters = filters_from(args)
    results = client.iter_search(filters, sort=args.sort, limit=args.limit)
    with open_writer(args) as w:
        if args.details:
            ids = [s.id for s in results]
            for ref, item, err in client.get_listings(ids, phones=args.phones, workers=args.workers):
                if item:
                    w.write(item)
                else:
                    print(f"{ref}: {err}", file=sys.stderr)
        else:
            w.write_all(results)
    return 0


def cmd_ids(client: BinaClient, args) -> int:
    for s in client.iter_search(filters_from(args), sort=args.sort, limit=args.limit):
        print(s.id, flush=True)
    return 0


def cmd_count(client: BinaClient, args) -> int:
    print(client.count(filters_from(args)))
    return 0


def cmd_phones(client: BinaClient, args) -> int:
    with open_writer(args, single=len(args.refs) == 1) as w:
        for ref in args.refs:
            try:
                w.write({"id": ref, "phones": client.get_phones(ref)})
            except BinaError as exc:
                print(f"{ref}: {exc}", file=sys.stderr)
    return 0


def cmd_agency(client: BinaClient, args) -> int:
    filters = filters_from(args)
    if args.ids:
        info, ids = client.agency_ids(args.ref, filters, args.sort)
        with open_writer(args, single=True) as w:
            w.write({"agency": info, "count": len(ids), "ids": ids})
        return 0
    info, rows = client.agency_listings(
        args.ref, filters, args.sort, details=args.details, phones=args.phones, workers=args.workers
    )
    print(f"{info['name']} ({info['id']}): {len(rows)} listings", file=sys.stderr)
    with open_writer(args) as w:
        w.write_all(rows)
    return 0


def cmd_agencies(client: BinaClient, args) -> int:
    rows = client.agencies(args.name, args.limit)
    with open_writer(args) as w:
        w.write_all(rows)
    return 0


def cmd_reference(client: BinaClient, args) -> int:
    if args.command == "cities":
        rows = client.cities()
    elif args.command == "categories":
        rows = client.categories()
    else:
        rows = client.locations(args.city_slug)
    with open_writer(args) as w:
        w.write_all(rows)
    return 0


def cmd_sitemap(client: BinaClient, args) -> int:
    ids = client.sitemap_ids()
    for i in ids[: args.limit] if args.limit else ids:
        print(i)
    return 0


def cmd_watch(client: BinaClient, args) -> int:
    args.format, args.output, args.compact = "jsonl", None, True
    stream = client.watch(
        interval=args.interval,
        filters=filters_from(args),
        batch=args.batch,
        details=not args.ids_only,
        phones=args.phones,
        workers=args.workers,
        include_existing=args.include_existing,
    )
    w = Writer(sys.stdout, "jsonl")
    try:
        for item in stream:
            w.write({"id": item} if isinstance(item, str) else item)
    except KeyboardInterrupt:
        pass
    return 0


def cmd_serve(args) -> int:
    try:
        import uvicorn
    except ImportError:
        print("error: the API needs extra packages: pip install 'bina-az-scraper[api]'", file=sys.stderr)
        return 2
    uvicorn.run("bina_scraper.api:app", host=args.host, port=args.port, reload=args.reload)
    return 0


COMMANDS = {
    "get": cmd_get,
    "newest": cmd_newest,
    "search": cmd_search,
    "ids": cmd_ids,
    "count": cmd_count,
    "phones": cmd_phones,
    "agency": cmd_agency,
    "agencies": cmd_agencies,
    "cities": cmd_reference,
    "categories": cmd_reference,
    "locations": cmd_reference,
    "sitemap": cmd_sitemap,
    "watch": cmd_watch,
}


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    level = logging.WARNING - 10 * min(args.verbose, 2)
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")
    if args.command == "serve":
        return cmd_serve(args)
    client = BinaClient(proxy=args.proxy, timeout=args.timeout, retries=args.retries, delay=args.delay)
    try:
        return COMMANDS[args.command](client, args)
    except FilterError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except NotFound as exc:
        print(f"not found: {exc}", file=sys.stderr)
        return 1
    except BinaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except BrokenPipeError:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        return 0
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
