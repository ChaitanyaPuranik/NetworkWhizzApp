import logging

import httpx
from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

from ..config import get_settings
from ..dependencies import CurrentUser

router = APIRouter(prefix="/companies", tags=["companies"])
log = logging.getLogger("uvicorn.error")

SEARCH_URL = "https://api.logo.dev/v2/search"


class CompanyResult(BaseModel):
    name: str
    domain: str


@router.get("/search", response_model=list[CompanyResult])
async def search_companies(
    request: Request,
    _: CurrentUser,  # Searches cost credits, so only signed-in users may run them.
    q: str = Query(min_length=2, max_length=80),
):
    """Company suggestions from Logo.dev. Empty when search is off or unavailable."""
    key = get_settings().logo_dev_secret_key
    if not key:
        return []
    try:
        res = await request.app.state.http.get(
            SEARCH_URL,
            params={"q": q, "method": "typeahead", "limit": 8},
            headers={"Authorization": f"Bearer {key}"},
        )
        res.raise_for_status()
        return [CompanyResult(**item) for item in res.json()["data"]]
    except httpx.HTTPStatusError as exc:
        log.warning("Logo.dev search failed with status %s", exc.response.status_code)
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        log.warning("Logo.dev search failed: %s", type(exc).__name__)
    return []
