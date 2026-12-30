import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.dependencies import get_supabase
from app.main import app
from app.services.supabase import Supabase

USER = {"id": "u1", "email": "a@example.com"}
TORONTO = 6167865  # GeoNames id


@pytest.fixture
def api():
    """A test client whose Supabase calls are answered by `api.reply`."""

    class Api:
        calls: list[httpx.Request] = []
        reply = staticmethod(lambda request: httpx.Response(200, json={}))

    def handler(request):
        Api.calls.append(request)
        return Api.reply(request)

    Api.calls = []
    fake = Supabase(
        httpx.AsyncClient(transport=httpx.MockTransport(handler)), "https://db.test", "key"
    )
    app.dependency_overrides[get_supabase] = lambda: fake
    with TestClient(app) as client:
        Api.client = client
        yield Api
    app.dependency_overrides.clear()


SIGNUP = {
    "full_name": "Ada",
    "email": " A@Example.com ",
    "password": "password1",
    "redirect_to": "http://localhost:8081/auth/callback",
}


def test_signup_uses_pkce_and_stores_name(api):
    api.reply = lambda r: httpx.Response(200, json={**USER, "identities": [{}]})
    res = api.client.post("/auth/signup", json=SIGNUP)
    assert res.status_code == 201
    assert res.json()["code_verifier"] and res.json()["session"] is None
    sent = json.loads(api.calls[0].content)
    assert sent["email"] == "a@example.com"
    assert sent["data"] == {"full_name": "Ada"}
    assert sent["code_challenge_method"] == "s256"


def test_signup_existing_email(api):
    api.reply = lambda r: httpx.Response(200, json={**USER, "identities": []})
    res = api.client.post("/auth/signup", json=SIGNUP)
    assert res.status_code == 409
    assert "already exists" in res.json()["detail"]


def test_short_password_is_rejected_without_echo(api):
    res = api.client.post("/auth/signup", json={**SIGNUP, "password": "short"})
    assert res.status_code == 422
    assert "short" not in res.json()["detail"].split(":")[0]
    assert api.calls == []


def test_login(api):
    api.reply = lambda r: httpx.Response(
        200,
        json={"access_token": "a", "refresh_token": "r", "expires_in": 3600, "user": USER},
    )
    res = api.client.post("/auth/login", json={"email": "a@example.com", "password": "x"})
    assert res.status_code == 200
    assert res.json()["user"] == USER


def test_login_error_is_passed_on(api):
    api.reply = lambda r: httpx.Response(400, json={"msg": "Invalid login credentials"})
    res = api.client.post("/auth/login", json={"email": "a@example.com", "password": "x"})
    assert res.status_code == 400
    assert res.json() == {"detail": "Invalid login credentials"}


def test_profile_requires_a_token(api):
    assert api.client.get("/profile").status_code == 401
    assert api.calls == []


def test_profile_save_takes_identity_from_token(api):
    api.reply = lambda r: (
        httpx.Response(200, json=USER) if r.url.path == "/auth/v1/user" else httpx.Response(201)
    )
    res = api.client.put(
        "/profile",
        headers={"Authorization": "Bearer tok"},
        json={
            "id": "someone-else",
            "city_id": TORONTO,
            "region": "made up",
            "career_field": "Fintech",
            "career_stage": "early",
            "interested_companies": list("abcde"),
            "interested_job_titles": list("abcde"),
        },
    )
    assert res.status_code == 204
    saved = api.calls[1]
    sent = json.loads(saved.content)
    assert sent["id"] == "u1"
    assert (sent["region"], sent["province"], sent["country"]) == ("Toronto", "Ontario", "canada")
    assert saved.headers["authorization"] == "Bearer tok"


@pytest.mark.parametrize(
    "change",
    [{"city_id": 1}, {"career_stage": None}, {"topics": list("abcdefghijk")}, {"interested_companies": list("abcd")}, {"interested_job_titles": list("abcdefghijklmnop")}],
)
def test_profile_rejects_unknown_city_and_too_many_targets(api, change):
    api.reply = lambda r: httpx.Response(200, json=USER)
    body = {
        "city_id": TORONTO,
        "career_field": "Fintech",
        "career_stage": "early",
        "interested_companies": list("abcde"),
        "interested_job_titles": list("abcde"),
        **change,
    }
    res = api.client.put("/profile", headers={"Authorization": "Bearer tok"}, json=body)
    assert res.status_code == 422
    assert all(r.url.path == "/auth/v1/user" for r in api.calls)


def test_city_search(api):
    def find(country, q):
        return api.client.get("/places/cities", params={"country": country, "q": q}).json()

    assert find("canada", "toro")[0] == {"id": TORONTO, "name": "Toronto", "province": "Ontario"}
    assert find("canada", "montreal")[0]["name"] == "Montréal"
    assert find("germany", "muen")[0]["name"] == "Munich"
    assert find("canada", "  ") == []
    assert "canada" in api.client.get("/places/countries").json()


def test_company_search(api, monkeypatch):
    sent = []

    def logo_dev(request):
        sent.append(request)
        item = {"object": "search_result", "name": "Hatch", "domain": "hatch.com"}
        return httpx.Response(200, json={"data": [item]})

    monkeypatch.setattr(get_settings(), "logo_dev_secret_key", "sk_test")
    monkeypatch.setattr(
        app.state, "http", httpx.AsyncClient(transport=httpx.MockTransport(logo_dev))
    )
    api.reply = lambda r: httpx.Response(200, json=USER)

    assert api.client.get("/companies/search?q=hat").status_code == 401
    res = api.client.get("/companies/search?q=hat", headers={"Authorization": "Bearer t"})
    assert res.json() == [{"name": "Hatch", "domain": "hatch.com"}]
    assert sent[0].headers["Authorization"] == "Bearer sk_test"


def test_events_are_the_users_own_and_still_open(api):
    saved = {
        "id": 1,
        "name": "Meetup",
        "start_date": "2030-01-02",
        "location": "Toronto",
        "url": "https://x.test",
        "apply_deadline": None,
    }
    api.reply = lambda r: httpx.Response(
        200, json=USER if r.url.path == "/auth/v1/user" else [saved]
    )

    assert api.client.get("/events").status_code == 401
    res = api.client.get("/events", headers={"Authorization": "Bearer tok"})

    assert res.json() == [saved]
    sent = api.calls[-1]
    assert sent.url.params["user_id"] == "eq.u1"
    assert sent.url.params["expires_on"].startswith("gte.")
    assert sent.headers["authorization"] == "Bearer tok"
