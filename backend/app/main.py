from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .routers import auth, companies, events, places, profile
from .services.supabase import SupabaseError


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(timeout=10) as client:
        app.state.http = client
        yield


app = FastAPI(title="NetworkWhizz API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in get_settings().allowed_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(SupabaseError)
async def supabase_error(_: Request, exc: SupabaseError):
    return JSONResponse({"detail": exc.message}, status_code=exc.status)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    # A single readable string, and no echo of the submitted values.
    first = exc.errors()[0]
    field = first["loc"][-1]
    return JSONResponse({"detail": f"{field}: {first['msg']}"}, status_code=422)


app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(places.router)
app.include_router(companies.router)
app.include_router(events.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
