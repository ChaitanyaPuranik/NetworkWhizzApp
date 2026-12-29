from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import get_settings
from .schemas import User
from .services.supabase import Supabase, SupabaseError


def get_supabase(request: Request) -> Supabase:
    settings = get_settings()
    return Supabase(
        request.app.state.http, settings.supabase_url, settings.supabase_publishable_key
    )


SupabaseDep = Annotated[Supabase, Depends(get_supabase)]

bearer = HTTPBearer(auto_error=False)


def get_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> str:
    if not credentials:
        raise HTTPException(401, "Sign in to continue.")
    return credentials.credentials


Token = Annotated[str, Depends(get_token)]


async def get_current_user(token: Token, supabase: SupabaseDep) -> User:
    """Ask Supabase who the token belongs to; this also rejects expired tokens."""
    try:
        data = await supabase.request("GET", "/auth/v1/user", token=token)
    except SupabaseError as exc:
        if exc.status in (401, 403):
            raise HTTPException(401, "Your session has expired. Log in again.") from exc
        raise
    return User(id=data["id"], email=data.get("email"))


CurrentUser = Annotated[User, Depends(get_current_user)]
