"""The shape of an event, and the rules for keeping one. No AI involved.

Field names follow https://schema.org/Event. `applyDeadline` is our own addition.
"""

import re
from datetime import date

from pydantic import BaseModel, Field

ONLINE = "Online"


class FoundEvent(BaseModel):
    """An event as read from a page. Anything the page does not state is null."""

    name: str | None = Field(None, description="Title of the event")
    startDate: str | None = Field(None, description="First day, as YYYY-MM-DD")
    location: str | None = Field(
        None, description=f'City and region or venue, or "{ONLINE}" if it is online only'
    )
    applyDeadline: str | None = Field(
        None, description="Last day to apply or register, as YYYY-MM-DD"
    )


class PageEvents(BaseModel):
    events: list[FoundEvent] = Field(description="Empty if the page has no events")


class Event(BaseModel):
    """An event worth keeping: every required field is filled in."""

    name: str
    startDate: date
    location: str
    url: str
    applyDeadline: date | None = None

    @property
    def expires_on(self) -> date:
        """The last day the event is worth showing."""
        return self.applyDeadline or self.startDate


def _text(value: str | None) -> str:
    return " ".join((value or "").split())


def _date(value: str | None) -> date | None:
    try:
        return date.fromisoformat(_text(value))
    except ValueError:
        return None


def keep(found: list[FoundEvent], url: str, today: date) -> list[Event]:
    """Drops events that are missing a required field or can no longer be joined.

    `url` is the page the events were read from, so the model never supplies a link.
    """
    events = []
    for item in found:
        name, location, start = _text(item.name), _text(item.location), _date(item.startDate)
        if not (name and location and start):
            continue
        deadline = _date(item.applyDeadline)
        if start < today or (deadline and deadline < today):
            continue
        events.append(
            Event(name=name, startDate=start, location=location, url=url, applyDeadline=deadline)
        )
    return events


def _words(value: str) -> set[str]:
    return set(re.findall(r"\w+", value.casefold()))


def _same_event(a: Event, b: Event) -> bool:
    """Same day, matching place and matching name.

    Deliberately strict: showing an event twice is better than hiding a different one.
    """
    if a.startDate != b.startDate:
        return False
    # "Toronto" matches "Toronto, ON".
    place_a, place_b = _words(a.location), _words(b.location)
    if not (place_a <= place_b or place_b <= place_a):
        return False
    short, long = sorted((_words(a.name), _words(b.name)), key=len)
    # A name may be a shorter form of the other, if enough of it is there to tell.
    return short == long or (len(short) >= 3 and short <= long)


def dedupe(events: list[Event]) -> list[Event]:
    """One entry per event, keeping the most detailed copy. Soonest first."""
    unique: list[Event] = []
    # Most detailed first, so that the copy kept does not depend on page order.
    for event in sorted(
        events, key=lambda e: (e.applyDeadline is None, -len(e.location), -len(e.name), e.url)
    ):
        if not any(_same_event(event, other) for other in unique):
            unique.append(event)
    return sorted(unique, key=lambda e: (e.startDate, e.name))
