import asyncio
import json

import httpx
import pytest

from app.recommendation.queries import SearchQuery
from app.services.tavily import SearchError, search_all


def run(handler, queries, key="tvly-test"):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await search_all(client, key, queries)

    return asyncio.run(go())


def page(url, score):
    return {"url": url, "title": url, "content": "text", "score": score}


def test_sends_country_only_when_known_and_merges_duplicates():
    sent = []

    def handler(request):
        body = json.loads(request.content)
        sent.append(body)
        assert request.headers["Authorization"] == "Bearer tvly-test"
        score = 0.9 if body["query"] == "b" else 0.4
        return httpx.Response(200, json={"results": [page("https://x.test", score)]})

    results = run(handler, [SearchQuery("a", "canada"), SearchQuery("b", None)])

    assert [(r.url, r.score, r.query) for r in results] == [("https://x.test", 0.9, "b")]
    bodies = {b["query"]: b for b in sent}
    assert bodies["a"]["country"] == "canada"
    assert "country" not in bodies["b"]
    assert bodies["a"]["search_depth"] == "basic"


def test_one_failed_query_is_skipped():
    def handler(request):
        if json.loads(request.content)["query"] == "a":
            return httpx.Response(429)
        return httpx.Response(200, json={"results": [page("https://y.test", 0.5)]})

    results = run(handler, [SearchQuery("a", None), SearchQuery("b", None)])

    assert [r.url for r in results] == ["https://y.test"]


def test_all_queries_failing_is_an_error_not_an_empty_result():
    with pytest.raises(SearchError, match="status 401"):
        run(lambda r: httpx.Response(401), [SearchQuery("a", None)])


def test_missing_key_sends_nothing():
    def handler(request):
        raise AssertionError("no request expected")

    with pytest.raises(SearchError, match="TAVILY_API_KEY"):
        run(handler, [SearchQuery("a", None)], key="")
