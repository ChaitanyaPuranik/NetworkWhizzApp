"""Debugging only: runs the whole event pipeline and prints every stage.

From backend/:
    .venv\\Scripts\\python -m scripts.pipeline            reads 5 pages
    .venv\\Scripts\\python -m scripts.pipeline --limit 0  reads every page

Change PROFILE to test other searches. Costs one Tavily credit per search, one per
5 pages read, and one Gemini request per page. Nothing is saved.
"""

import argparse
import asyncio
import logging
import sys
from datetime import date

import httpx

from app.config import get_settings
from app.recommendation.events import FoundEvent, dedupe, keep
from app.recommendation.prefilter import old_link, old_page
from app.recommendation.queries import build_queries
from app.schemas import Profile
from app.services.gemini import extract_events, make_extractor
from app.services.tavily import extract_pages, search_all
      
PROFILE = Profile(
    region="Toronto",
    province="Ontario",
    country="canada",
    career_field="Software Developer",
    career_stage="student",
    topics=["Cloud", "Payments"],
    interested_companies=["Shopify", "Dayforce"],
    event_format="in_person",
)


def heading(text: str) -> None:
    print(f"\n=== {text} ===")


def why_dropped(item: FoundEvent) -> str:
    fields = ("name", "startDate", "location")
    missing = [f for f in fields if not (getattr(item, f) or "").strip()]
    return f"missing {', '.join(missing)}" if missing else "past, closed or unreadable date"


async def main(limit: int) -> None:
    settings = get_settings()
    # Made first, so a missing key stops the script before it spends any credits.
    extractor = make_extractor(settings.gemini_api_key, settings.gemini_model)

    heading("1. Queries")
    queries = build_queries(PROFILE)
    for q in queries:
        print(f"  {q.text}  (country: {q.country})")

    async with httpx.AsyncClient(timeout=60) as client:
        heading("2. Tavily search")
        results = await search_all(client, settings.tavily_api_key, queries)
        today = date.today()
        skipped = {r.url: old_link(r.url, r.title, today) for r in results}
        upcoming = [r for r in results if not skipped[r.url]]
        chosen = upcoming[:limit] if limit else upcoming
        marked = {r.url for r in chosen}
        for number, r in enumerate(results, 1):
            mark = "*" if r.url in marked else " "
            print(f"{mark}{number:3}. {r.score:.2f}  {r.title[:80]}\n        {r.url}")
            if skipped[r.url]:
                print(f"        SKIPPED, not read: {skipped[r.url]}")
        print(f"\n{len(results)} pages found. Reading the {len(chosen)} marked *.")

        heading("3. Page text and past-event check")
        read = await extract_pages(client, settings.tavily_api_key, [r.url for r in chosen])
        pages = {}
        for url, content in read.items():
            reason = old_page(content, today)
            print(f"  {len(content):7} characters  {url}")
            if reason:
                print(f"           SKIPPED, not sent to Gemini: {reason}")
            else:
                pages[url] = content

    heading(f"4. Gemini ({settings.gemini_model}) and cleaning")
    found = await extract_events(extractor, pages)
    kept = []
    for url, items in found.items():
        print(f"\n{url}\n  Gemini returned {len(items)} event(s)")
        for item in items:
            events = keep([item], url, today)
            kept += events
            print(f"  {'KEPT' if events else 'DROPPED: ' + why_dropped(item)}")
            for field, value in item.model_dump().items():
                print(f"      {field}: {value}")

    heading("5. Final events")
    unique = dedupe(kept)
    for e in unique:
        print(f"  {e.startDate}  {e.name}  ({e.location}), expires {e.expires_on}")
        print(f"      {e.url}")
    print(
        f"\n{len(chosen)} pages chosen, {len(read)} read, {len(pages)} sent to Gemini, "
        f"{len(found)} processed, {sum(map(len, found.values()))} events returned, {len(kept)} kept, "
        f"{len(unique)} after removing duplicates"
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser(description="Run the event pipeline and print every stage.")
    args.add_argument("--limit", type=int, default=5, help="pages to read; 0 reads all")
    options = args.parse_args()
    if options.limit < 0:
        args.error("--limit cannot be negative")
    logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
    sys.stdout.reconfigure(errors="replace")  # titles can hold any character
    asyncio.run(main(options.limit))
