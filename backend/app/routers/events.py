import logging
from datetime import date, datetime, timezone

import httpx
from fastapi import APIRouter, HTTPException

from ..config import get_settings
from ..dependencies import AdminDep, CurrentUser, SupabaseDep, Token
from ..recommendation.events import Event, same_event
from ..recommendation.limits import describe, queries_key, wait_left
from ..recommendation.queries import build_queries
from ..schemas import Profile, RefreshResult, SavedEvent
from ..services.discovery import find_events
from ..services.gemini import ExtractionError
from ..services.tavily import SearchError

log = logging.getLogger("uvicorn.error")
# Users with a search in progress, so that a double tap does not start two.
running: set[str] = set()

router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=list[SavedEvent])
async def read_events(user: CurrentUser, token: Token, supabase: SupabaseDep):
    """The user's saved events that can still be joined, soonest first.

    Reads the database only; it never searches the web.
    """
    return await supabase.request(
        "GET",
        "/rest/v1/events",
        token=token,
        params={
            "user_id": f"eq.{user.id}",
            "expires_on": f"gte.{date.today().isoformat()}",
            "select": ",".join(SavedEvent.model_fields),
            "order": "start_date,name",
        },
    )


@router.post("/refresh", response_model=RefreshResult)
async def refresh_events(user: CurrentUser, token: Token, supabase: SupabaseDep, admin: AdminDep):
    """Searches the web with the user's profile and saves any new events."""
    settings = get_settings()
    if not (settings.tavily_api_key and settings.gemini_api_key):
        raise HTTPException(503, "Event search is not set up: an API key is missing.")

    rows = await supabase.request(
        "GET",
        "/rest/v1/profiles",
        token=token,
        params={"id": f"eq.{user.id}", "select": ",".join(Profile.model_fields)},
    )
    profile = Profile(**rows[0]) if rows else None
    queries = build_queries(profile) if profile else []
    if not queries:
        raise HTTPException(422, "Complete your profile with a city and career field first.")

    if user.id in running:
        raise HTTPException(429, "A search is already running.")
    running.add(user.id)
    try:
        return await _search_and_save(user.id, profile, queries_key(queries), admin)
    finally:
        running.discard(user.id)


async def _search_and_save(user_id: str, profile: Profile, key: str, admin) -> RefreshResult:
    mine = {"user_id": f"eq.{user_id}"}
    logs = await admin.request("GET", "/rest/v1/event_searches", params=mine)
    last = logs[0] if logs else None
    now = datetime.now(timezone.utc)
    if last:
        at = datetime.fromisoformat(last["searched_at"])
        if left := wait_left(last["queries_key"], at, key, now):
            raise HTTPException(429, f"You searched recently. Try again in {describe(left)}.")

    async def record(finished_key: str, turn: int):
        await admin.request(
            "POST",
            "/rest/v1/event_searches",
            headers={"Prefer": "resolution=merge-duplicates,return=minimal"},
            json={
                "user_id": user_id,
                "searched_at": now.isoformat(),
                "queries_key": finished_key,
                "turn": turn,
            },
        )

    # Repeating a search moves on to the topics and companies not covered last time.
    same = bool(last) and last["queries_key"] == key
    turn = last["turn"] + 1 if same else 0
    # Recorded before searching, so that a failing run cannot be repeated at once.
    await record("", turn)

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            found = await find_events(client, get_settings(), build_queries(profile, turn))
    except (SearchError, ExtractionError) as exc:
        log.warning("Event search failed: %s", exc)
        raise HTTPException(502, "The event search failed. Try again later.") from exc

    added = await _save(user_id, found, replace=not same, admin=admin)
    await record(key, turn)
    return RefreshResult(found=len(found), added=added)


async def _save(user_id: str, found: list[Event], *, replace: bool, admin) -> int:
    """Saves events not already listed. `replace` drops those from an older profile."""
    if not found:
        return 0
    mine = {"user_id": f"eq.{user_id}"}
    saved = await admin.request("GET", "/rest/v1/events", params=mine)
    old = [] if replace else [
        Event(
            name=row["name"], startDate=row["start_date"], location=row["location"],
            url=row["url"], applyDeadline=row["apply_deadline"],
        )
        for row in saved
    ]
    new = [e for e in found if not any(same_event(e, other) for other in old)]
    if new:
        await admin.request(
            "POST",
            "/rest/v1/events",
            params={"on_conflict": "user_id,url,name,start_date"},
            headers={"Prefer": "resolution=ignore-duplicates,return=minimal"},
            json=[
                {
                    "user_id": user_id,
                    "name": e.name,
                    "start_date": e.startDate.isoformat(),
                    "location": e.location,
                    "url": e.url,
                    "apply_deadline": e.applyDeadline and e.applyDeadline.isoformat(),
                }
                for e in new
            ],
        )
    if replace and saved:
        # Removed only after the new ones are in, and only the rows read before that.
        kept = {(e.url, e.name, e.startDate.isoformat()) for e in new}
        stale = [
            str(row["id"]) for row in saved
            if (row["url"], row["name"], row["start_date"]) not in kept
        ]
        if stale:
            await admin.request(
                "DELETE",
                "/rest/v1/events",
                params={**mine, "id": f"in.({','.join(stale)})"},
            )
    return len(new)
