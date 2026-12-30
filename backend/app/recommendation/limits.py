"""How soon a user may search again. Each search costs Tavily credits and model calls."""

import hashlib
from datetime import datetime, timedelta

from .queries import SearchQuery

SAME_SEARCH = timedelta(days=7)
CHANGED_SEARCH = timedelta(hours=1)
UNFINISHED_SEARCH = timedelta(minutes=10)


def queries_key(queries: list[SearchQuery]) -> str:
    return hashlib.sha256(repr(queries).encode()).hexdigest()


def wait_left(last_key: str, last_at: datetime, key: str, now: datetime) -> timedelta | None:
    """How long until this search may run, or None if it may run now."""
    if not last_key:
        gap = UNFINISHED_SEARCH
    else:
        gap = SAME_SEARCH if last_key == key else CHANGED_SEARCH
    left = last_at + gap - now
    return left if left > timedelta(0) else None


def describe(left: timedelta) -> str:
    minutes = int(left.total_seconds() // 60) + 1
    for size, unit in ((1440, "day"), (60, "hour"), (1, "minute")):
        if minutes >= size:
            count = -(-minutes // size)  # rounded up
            return f"{count} {unit}{'' if count == 1 else 's'}"
    return "a minute"
