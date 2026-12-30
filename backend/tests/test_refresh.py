from datetime import date, datetime, timedelta, timezone
import json

import httpx
import pytest

from app.config import get_settings
from app.dependencies import get_admin
from app.main import app
from app.recommendation.events import Event
from app.recommendation.limits import describe, wait_left
from app.routers import events as router
from app.services.supabase import Supabase
from app.services.tavily import SearchError

from test_api import USER, api  # noqa: F401  (fixture)

NOW = datetime(2026, 6, 1, tzinfo=timezone.utc)
PROFILE = {
    "region": "Brampton",
    "country": "canada",
    "career_field": "Software Developer",
    "topics": [],
    "interested_companies": [],
    "interested_job_titles": [],
}
AUTH = {"Authorization": "Bearer tok"}


@pytest.mark.parametrize(
    "last_key, ago, waits",
    [
        ("a", timedelta(days=6), True),
        ("a", timedelta(days=8), False),
        ("b", timedelta(minutes=30), True),
        ("b", timedelta(hours=2), False),
        ("", timedelta(minutes=5), True),
        ("", timedelta(minutes=11), False),
    ],
)
def test_search_limits(last_key, ago, waits):
    assert bool(wait_left(last_key, NOW - ago, "a", NOW)) is waits


def test_wait_is_described():
    assert describe(timedelta(days=6, hours=1)) == "7 days"
    assert describe(timedelta(seconds=20)) == "1 minute"


@pytest.fixture
def refresh(api, monkeypatch):
    """The endpoint with a fake database and a fake search."""

    class Fake:
        log: list = []
        saved: list = []
        writes: list = []
        result = [Event(name="Meetup", startDate=date(2030, 1, 2), location="Brampton", url="https://n.test")]

    Fake.writes = []
    Fake.log, Fake.saved = [], []

    def database(request):
        path = request.url.path
        if request.method != "GET":
            Fake.writes.append((request.method, path, request))
            return httpx.Response(201)
        return httpx.Response(200, json=Fake.log if path.endswith("event_searches") else Fake.saved)

    admin = Supabase(httpx.AsyncClient(transport=httpx.MockTransport(database)), "https://db.test", "secret")
    app.dependency_overrides[get_admin] = lambda: admin

    async def find(client, settings, queries):
        if isinstance(Fake.result, Exception):
            raise Fake.result
        return Fake.result

    monkeypatch.setattr(router, "find_events", find)
    monkeypatch.setattr(get_settings(), "tavily_api_key", "t")
    monkeypatch.setattr(get_settings(), "gemini_api_key", "g")
    api.reply = lambda r: httpx.Response(200, json=USER if r.url.path == "/auth/v1/user" else [PROFILE])
    Fake.post = lambda: api.client.post("/events/refresh", headers=AUTH)
    return Fake


def test_first_search_saves_new_events_and_drops_old_ones(refresh):
    refresh.saved = [
        {"id": 7, "name": "Old", "start_date": "2030-01-01", "location": "Toronto",
         "url": "https://o.test", "apply_deadline": None}
    ]

    res = refresh.post()

    assert res.json() == {"found": 1, "added": 1}
    calls = [(method, path.rsplit("/", 1)[-1]) for method, path, _ in refresh.writes]
    assert calls == [("POST", "event_searches"), ("POST", "events"), ("DELETE", "events"), ("POST", "event_searches")]
    assert json.loads(refresh.writes[1][2].content)[0]["user_id"] == "u1"
    delete = refresh.writes[2][2].url.params
    assert (delete["user_id"], delete["id"]) == ("eq.u1", "in.(7)")


def test_recent_search_is_refused(refresh):
    refresh.log = [{"queries_key": "other", "searched_at": datetime.now(timezone.utc).isoformat(), "turn": 0}]

    res = refresh.post()

    assert res.status_code == 429
    assert refresh.writes == []


def test_failed_search_deletes_nothing(refresh):
    refresh.result = SearchError("status 500")

    res = refresh.post()

    assert res.status_code == 502
    assert [m for m, _, _ in refresh.writes] == ["POST"]
    assert router.running == set()
