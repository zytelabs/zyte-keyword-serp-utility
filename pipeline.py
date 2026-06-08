import argparse
import asyncio
import csv
import os
from datetime import datetime, timezone
from urllib.parse import urlparse

from dotenv import load_dotenv
from zyte_api import AsyncZyteAPI

from config import COUNTRIES, MAX_RESULTS, QUERIES, SEARCH_ENGINE_DOMAIN

load_dotenv()

OUTPUT_FILE = "output/results.csv"
FIELDNAMES = ["query", "country_code", "country_name", "rank", "domain", "title", "snippet", "url", "fetched_at"]


def extract_domain(url):
    try:
        return urlparse(url).netloc.lstrip("www.")
    except Exception:
        return ""


def build_items(queries, countries, max_results):
    items = []
    for query in queries:
        for country_code, country_name in countries:
            items.append({
                "meta": {"query": query, "country_code": country_code, "country_name": country_name},
                "payload": {
                    "domain": SEARCH_ENGINE_DOMAIN,
                    "query": query,
                    "include": ["organic"],
                    "maxResults": max_results,
                    # "style": "engineSpecific" is required for gl= to be accepted by the API.
                    # gl= sets the country for geo-targeted results (ISO 3166-1 alpha-2, lowercase).
                    "queryParameters": {"style": "engineSpecific", "gl": country_code.lower()},
                },
            })
    return items


async def fetch_one(session, payload, meta):
    result = await session.get(payload, endpoint="search")
    return meta, result


async def run(queries, countries, max_results, output_file):
    client = AsyncZyteAPI(api_key=os.environ["ZYTE_API_KEY"], n_conn=15)
    items = build_items(queries, countries, max_results)
    fetched_at = datetime.now(timezone.utc).isoformat()
    total = len(items)
    done = 0

    async with client.session() as session:
        # Create all tasks upfront so the client can dispatch up to n_conn=15 in parallel.
        # as_completed() then yields each future the moment it resolves, not in creation order.
        tasks = [
            asyncio.create_task(fetch_one(session, item["payload"], item["meta"]))
            for item in items
        ]

        with open(output_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            f.flush()

            for coro in asyncio.as_completed(tasks):
                done += 1
                try:
                    meta, result = await coro
                    for r in result.get("organicResults", []):
                        writer.writerow({
                            "query": meta["query"],
                            "country_code": meta["country_code"],
                            "country_name": meta["country_name"],
                            "rank": r.get("rank"),
                            "domain": extract_domain(r.get("url", "")),
                            "title": r.get("title", ""),
                            "snippet": r.get("snippet", ""),
                            "url": r.get("url", ""),
                            "fetched_at": fetched_at,
                        })
                    # Flush after each batch so partial results survive a crash or interrupt.
                    f.flush()
                    print(f"[{done}/{total}] {meta['query']!r} — {meta['country_name']}", flush=True)
                except Exception as e:
                    print(f"[{done}/{total}] ERROR: {e}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="SERP Atlas — Zyte /search pipeline")
    parser.add_argument("--queries", nargs="+", default=QUERIES)
    parser.add_argument("--countries", nargs="+", default=None,
                        help="Country codes to include, e.g. US DE JP (default: all from config.py)")
    parser.add_argument("--max-results", type=int, default=MAX_RESULTS,
                        help="Results per query/country (multiple of 10, max 100)")
    parser.add_argument("--output", default=OUTPUT_FILE)
    args = parser.parse_args()

    countries = (
        [c for c in COUNTRIES if c[0] in args.countries]
        if args.countries else COUNTRIES
    )

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    asyncio.run(run(args.queries, countries, args.max_results, args.output))
    print(f"\nDone. Output: {args.output}")


if __name__ == "__main__":
    main()
