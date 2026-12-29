"""Runs real Tavily searches for a made-up profile and prints what comes back.

Costs one Tavily credit per query. From backend/:
    .venv\\Scripts\\python -m scripts.try_search
"""

import asyncio
import sys

import httpx

from app.config import get_settings
from app.recommendation.queries import build_queries
from app.schemas import Profile
from app.services.tavily import search_all

SAMPLE = Profile(
    region="Toronto",
    province="Ontario",
    country="canada",
    career_field="Software Developer",
    career_stage="student",
    topics=["Cloud", "Payments"],
    interested_companies=["Shopify", "Dayforce"],
    event_format="in_person",
)


async def main() -> None:
    queries = build_queries(SAMPLE)
    print(queries)
    async with httpx.AsyncClient(timeout=20) as client:
        results = await search_all(client, get_settings().tavily_api_key, queries)

    for query in queries:
        print(f"\n{query.text}")
        for r in results:
            if r.query == query.text:
                print(f"  {r.score:.2f}  {r.title[:90]}\n        {r.url}")
    print(f"\n{len(results)} different pages from {len(queries)} searches")


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # titles can hold any character
    asyncio.run(main())
