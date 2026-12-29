from fastapi import APIRouter, HTTPException, Response

from .. import places
from ..dependencies import CurrentUser, SupabaseDep, Token
from ..schemas import Profile, ProfileUpdate

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=Profile | None)
async def read_profile(user: CurrentUser, token: Token, supabase: SupabaseDep):
    rows = await supabase.request(
        "GET",
        "/rest/v1/profiles",
        token=token,
        params={"id": f"eq.{user.id}", "select": ",".join(Profile.model_fields)},
    )
    return rows[0] if rows else None


@router.put("", status_code=204)
async def save_profile(
    body: ProfileUpdate, user: CurrentUser, token: Token, supabase: SupabaseDep
):
    city = places.get_city(body.city_id)
    if city is None:
        raise HTTPException(422, "Choose a city from the list")
    # id and email come from the verified token, never from the request body.
    await supabase.request(
        "POST",
        "/rest/v1/profiles",
        token=token,
        headers={"Prefer": "resolution=merge-duplicates,return=minimal"},
        json={
            **body.model_dump(),
            "region": city.name,
            "province": city.province or None,
            "country": city.country,
            "id": user.id,
            "email": user.email,
            "onboarding_completed": True,
        },
    )
    return Response(status_code=204)
