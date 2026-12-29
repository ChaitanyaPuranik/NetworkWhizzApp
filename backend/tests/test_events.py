import asyncio
import json
from datetime import date

import httpx
import pytest

from app.recommendation.events import Event, FoundEvent, PageEvents, dedupe, keep
from app.services.gemini import ExtractionError, extract_events, make_extractor
from app.services.tavily import SearchError, extract_pages

TODAY = date(2026, 6, 1)


def found(**changes):
    values = {"name": "Meetup", "startDate": "2026-06-10", "location": "Toronto"}
    return FoundEvent(**(values | changes))


def test_keeps_complete_upcoming_events_with_the_page_url():
    events = keep([found(applyDeadline="2026-06-01")], "https://x.test", TODAY)

    assert [(e.name, e.url, e.startDate) for e in events] == [
        ("Meetup", "https://x.test", date(2026, 6, 10))
    ]


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "  "},
        {"location": None},
        {"startDate": None},
        {"startDate": "next Thursday"},
        {"startDate": "2026-05-31"},
        {"applyDeadline": "2026-05-31"},
    ],
)
def test_drops_incomplete_and_expired_events(changes):
    assert keep([found(**changes)], "https://x.test", TODAY) == []


def event(name, location="Toronto", day=10, url="https://x.test", deadline=None):
    return Event(
        name=name, location=location, url=url,
        startDate=date(2026, 6, day), applyDeadline=deadline,
    )


def test_merges_copies_and_keeps_the_most_detailed():
    events = dedupe(
        [
            event("Toronto Career Fair and Training Expo", url="https://a.test"),
            event("Toronto Career Fair and Training Expo!", "Toronto, ON", url="https://b.test"),
            event("The Toronto Career Fair and Training Expo", url="https://c.test"),
        ]
    )

    assert [(e.url, e.location) for e in events] == [("https://b.test", "Toronto, ON")]


@pytest.mark.parametrize(
    "other",
    [
        event("Cloud Meetup", day=11),
        event("Cloud Meetup", "Ottawa"),
        event("Payments Meetup"),
        event("Cloud Meetup for Senior Leaders"),
    ],
)
def test_keeps_events_that_differ(other):
    assert len(dedupe([event("Cloud Meetup"), other])) == 2


def test_expires_at_the_deadline_or_else_the_start():
    assert event("Meetup").expires_on == date(2026, 6, 10)
    assert event("Meetup", deadline=date(2026, 6, 2)).expires_on == date(2026, 6, 2)


def read_pages(handler, urls, key="tvly-test"):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await extract_pages(client, key, urls)

    return asyncio.run(go())


def test_reads_pages_in_batches_and_skips_failures():
    sizes = []

    def handler(request):
        urls = json.loads(request.content)["urls"]
        sizes.append(len(urls))
        return httpx.Response(
            200,
            json={
                "results": [{"url": u, "raw_content": "text"} for u in urls[1:]],
                "failed_results": [{"url": urls[0], "error": "blocked"}],
            },
        )

    pages = read_pages(handler, [f"https://x.test/{i}" for i in range(25)])

    assert sizes == [20, 5]
    assert len(pages) == 23


def test_page_reading_failure_is_an_error():
    with pytest.raises(SearchError, match="status 429"):
        read_pages(lambda r: httpx.Response(429), ["https://x.test"])


class FakeExtractor:
    async def ainvoke(self, messages):
        if "broken" in messages[1].content:
            raise RuntimeError
        return PageEvents(events=[found()])


def test_one_failed_page_is_skipped():
    pages = {"https://a.test": "fine", "https://b.test": "broken"}

    result = asyncio.run(extract_events(FakeExtractor(), pages))

    assert list(result) == ["https://a.test"]


def test_every_page_failing_is_an_error():
    with pytest.raises(ExtractionError):
        asyncio.run(extract_events(FakeExtractor(), {"https://b.test": "broken"}))


def test_missing_gemini_key_is_an_error():
    with pytest.raises(ExtractionError, match="GEMINI_API_KEY"):
        make_extractor("", "any-model")
