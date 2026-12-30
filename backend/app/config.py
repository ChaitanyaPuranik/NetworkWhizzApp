from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from backend/.env or the environment."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env", extra="ignore"
    )

    supabase_url: str
    supabase_publishable_key: str
    # Lets the backend save events. Bypasses row level security; never expose it.
    supabase_secret_key: str = ""
    allowed_origins: str = "http://localhost:8081"
    # Empty turns company search off; the form still has its built-in suggestions.
    logo_dev_secret_key: str = ""
    # Empty means no web search for events.
    tavily_api_key: str = ""
    # Empty means pages cannot be read into events.
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"


@lru_cache
def get_settings() -> Settings:
    return Settings()
