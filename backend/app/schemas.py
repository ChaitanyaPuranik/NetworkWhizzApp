from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

EMAIL_PATTERN = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"


class EmailBody(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=254)

    @field_validator("email", mode="before")
    @classmethod
    def normalize(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class SignUpBody(EmailBody):
    full_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=8, max_length=72)
    redirect_to: str


class LoginBody(EmailBody):
    password: str = Field(min_length=1)


class ResendBody(EmailBody):
    redirect_to: str


class RefreshBody(BaseModel):
    refresh_token: str


class ExchangeBody(BaseModel):
    code: str
    code_verifier: str


class User(BaseModel):
    id: str
    email: str | None = None


class Session(BaseModel):
    access_token: str
    refresh_token: str
    expires_at: int
    user: User


class SignUpResult(BaseModel):
    code_verifier: str
    # Only set when email confirmation is switched off in Supabase.
    session: Session | None = None


MIN_TARGETS = 5
MAX_TARGETS = 15
MAX_TOPICS = 10
CareerStage = Literal["student", "early", "mid", "senior"]


class Profile(BaseModel):
    full_name: str | None = None
    region: str | None = None
    country: str | None = None
    province: str | None = None
    city_id: int | None = None
    career_field: str | None = None
    career_stage: CareerStage | None = None
    topics: list[str] = []
    interested_companies: list[str] = []
    interested_job_titles: list[str] = []
    college: str | None = None
    past_experience: str | None = None
    goals: str | None = None
    event_format: Literal["online", "in_person", "either"] | None = None


class ProfileUpdate(Profile):
    # The server fills region, province and country from this id.
    city_id: int
    career_field: str = Field(min_length=1)
    career_stage: CareerStage
    topics: list[str] = Field(default=[], max_length=MAX_TOPICS)
    interested_companies: list[str] = Field(min_length=MIN_TARGETS, max_length=MAX_TARGETS)
    interested_job_titles: list[str] = Field(min_length=MIN_TARGETS, max_length=MAX_TARGETS)


class SavedEvent(BaseModel):
    """An event as the app shows it."""

    id: int
    name: str
    start_date: date
    location: str
    url: str
    apply_deadline: date | None = None


class RefreshResult(BaseModel):
    found: int
    added: int
