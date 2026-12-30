"""The whole event search for one profile: search, filter, read, extract, clean."""

from datetime import date

import httpx

from ..config import Settings
from ..recommendation.events import Event, dedupe, keep
from ..recommendation.prefilter import old_link, old_page
from ..recommendation.queries import SearchQuery
from .gemini import extract_events, make_extractor
from .tavily import extract_pages, search_all

MAX_PAGES = 15  # Most pages read in one run, to stay within Gemini's free limits.


async def find_events(
    client: httpx.AsyncClient, settings: Settings, queries: list[SearchQuery]
) -> list[Event]:
    """Raises SearchError or ExtractionError if a whole stage fails."""
    today = date.today()
    extractor = make_extractor(settings.gemini_api_key, settings.gemini_model)

    results = await search_all(client, settings.tavily_api_key, queries)
    urls = [r.url for r in results if not old_link(r.url, r.title, today)][:MAX_PAGES]
    if not urls:
        return []
    pages = await extract_pages(client, settings.tavily_api_key, urls)
    pages = {url: text for url, text in pages.items() if not old_page(text, today)}

    found = await extract_events(extractor, pages)
    return dedupe([e for url, items in found.items() for e in keep(items, url, today)])
