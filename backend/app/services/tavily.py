"""Web search through Tavily. One query costs one credit at `basic` depth."""

import asyncio
import logging
from typing import NamedTuple

import httpx

from ..recommendation.queries import SearchQuery

SEARCH_URL = "https://api.tavily.com/search"
EXTRACT_URL = "https://api.tavily.com/extract"
EXTRACT_BATCH = 20  # Most pages Tavily reads in one request.
RESULTS_PER_QUERY = 5

log = logging.getLogger("uvicorn.error")


class SearchError(Exception):
    pass


class SearchResult(NamedTuple):
    url: str
    title: str
    # A short extract of the page, not the whole of it.
    snippet: str
    score: float
    # The search that found it.
    query: str


async def search(client: httpx.AsyncClient, key: str, query: SearchQuery) -> list[SearchResult]:
    body = {"query": query.text, "search_depth": "basic", "max_results": RESULTS_PER_QUERY}
    if query.country:
        body["country"] = query.country
    try:
        res = await client.post(
            SEARCH_URL, json=body, headers={"Authorization": f"Bearer {key}"}
        )
        res.raise_for_status()
        return [
            SearchResult(
                url=item["url"],
                title=item.get("title") or "",
                snippet=item.get("content") or "",
                score=item.get("score") or 0.0,
                query=query.text,
            )
            for item in res.json()["results"]
        ]
    except httpx.HTTPStatusError as exc:
        raise SearchError(f"status {exc.response.status_code}") from exc
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise SearchError(type(exc).__name__) from exc


async def search_all(
    client: httpx.AsyncClient, key: str, queries: list[SearchQuery]
) -> list[SearchResult]:
    """Runs the queries together and lists each page once, best score first.

    A failed query is logged and skipped. Raises SearchError if every query fails,
    so that an outage is not reported to the user as "no events found".
    """
    if not key:
        raise SearchError("TAVILY_API_KEY is not set")

    outcomes = await asyncio.gather(
        *(search(client, key, q) for q in queries), return_exceptions=True
    )
    best: dict[str, SearchResult] = {}
    errors = []
    for query, outcome in zip(queries, outcomes):
        if isinstance(outcome, SearchError):
            log.warning("Tavily search failed for %r: %s", query.text, outcome)
            errors.append(outcome)
            continue
        if isinstance(outcome, BaseException):
            raise outcome
        for result in outcome:
            if result.url not in best or result.score > best[result.url].score:
                best[result.url] = result

    if errors and len(errors) == len(queries):
        raise errors[0]
    return sorted(best.values(), key=lambda r: r.score, reverse=True)


async def extract_pages(client: httpx.AsyncClient, key: str, urls: list[str]) -> dict[str, str]:
    """The full text of each page, by URL. Costs one credit per 5 pages read.

    Pages that could not be read are left out. Raises SearchError if requests failed
    and nothing at all was read.
    """
    if not key:
        raise SearchError("TAVILY_API_KEY is not set")

    pages: dict[str, str] = {}
    error = None
    for start in range(0, len(urls), EXTRACT_BATCH):
        try:
            res = await client.post(
                EXTRACT_URL,
                json={"urls": urls[start : start + EXTRACT_BATCH], "extract_depth": "basic"},
                headers={"Authorization": f"Bearer {key}"},
            )
            res.raise_for_status()
            data = res.json()
            for item in data["results"]:
                if item.get("raw_content"):
                    pages[item["url"]] = item["raw_content"]
            for item in data.get("failed_results", []):
                log.warning("Tavily could not read %s: %s", item.get("url"), item.get("error"))
        except httpx.HTTPStatusError as exc:
            error = SearchError(f"status {exc.response.status_code}")
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
            error = SearchError(type(exc).__name__)
        if error:
            log.warning("Tavily extract failed: %s", error)

    if error and not pages:
        raise error
    return pages
