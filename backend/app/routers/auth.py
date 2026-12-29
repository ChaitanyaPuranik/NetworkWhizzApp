import base64
import hashlib
import secrets
import time

from fastapi import APIRouter, HTTPException, Response

from ..dependencies import CurrentUser, SupabaseDep, Token
from ..schemas import (
    ExchangeBody,
    LoginBody,
    RefreshBody,
    ResendBody,
    Session,
    SignUpBody,
    SignUpResult,
    User,
)
from ..services.supabase import SupabaseError

router = APIRouter(prefix="/auth", tags=["auth"])

ALREADY_EXISTS = "User with this email already exists. Log in."


def to_session(data: dict) -> Session:
    return Session(
        access_token=data["access_token"],
        refresh_token=data["refresh_token"],
        expires_at=data.get("expires_at") or int(time.time()) + data["expires_in"],
        user=User(id=data["user"]["id"], email=data["user"].get("email")),
    )


@router.post("/signup", status_code=201, response_model=SignUpResult)
async def sign_up(body: SignUpBody, supabase: SupabaseDep):
    # PKCE: only the device that signed up can turn the emailed code into a session.
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    try:
        data = await supabase.request(
            "POST",
            "/auth/v1/signup",
            params={"redirect_to": body.redirect_to},
            json={
                "email": body.email,
                "password": body.password,
                # Copied into public.profiles by a database trigger.
                "data": {"full_name": body.full_name.strip()},
                "code_challenge": challenge,
                "code_challenge_method": "s256",
            },
        )
    except SupabaseError as exc:
        if "already registered" in exc.message.lower():
            raise HTTPException(409, ALREADY_EXISTS) from exc
        raise

    if data.get("access_token"):
        return SignUpResult(code_verifier=verifier, session=to_session(data))
    # With email confirmation on, an existing account is reported as a success
    # whose user has no identities.
    user = data.get("user") or data
    if user.get("identities") == []:
        raise HTTPException(409, ALREADY_EXISTS)
    return SignUpResult(code_verifier=verifier)


async def token_grant(supabase: SupabaseDep, grant_type: str, payload: dict) -> Session:
    data = await supabase.request(
        "POST", "/auth/v1/token", params={"grant_type": grant_type}, json=payload
    )
    return to_session(data)


@router.post("/login", response_model=Session)
async def log_in(body: LoginBody, supabase: SupabaseDep):
    return await token_grant(
        supabase, "password", {"email": body.email, "password": body.password}
    )


@router.post("/refresh", response_model=Session)
async def refresh(body: RefreshBody, supabase: SupabaseDep):
    return await token_grant(supabase, "refresh_token", {"refresh_token": body.refresh_token})


@router.post("/exchange", response_model=Session)
async def exchange(body: ExchangeBody, supabase: SupabaseDep):
    return await token_grant(
        supabase, "pkce", {"auth_code": body.code, "code_verifier": body.code_verifier}
    )


@router.post("/resend", status_code=204)
async def resend(body: ResendBody, supabase: SupabaseDep):
    await supabase.request(
        "POST",
        "/auth/v1/resend",
        params={"redirect_to": body.redirect_to},
        json={"type": "signup", "email": body.email},
    )
    return Response(status_code=204)


@router.post("/logout", status_code=204)
async def log_out(token: Token, supabase: SupabaseDep):
    await supabase.request("POST", "/auth/v1/logout", token=token, params={"scope": "local"})
    return Response(status_code=204)


@router.get("/me", response_model=User)
async def me(user: CurrentUser):
    return user
