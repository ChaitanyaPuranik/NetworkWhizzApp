"""Skips pages that are clearly about the past, before they cost a model call.

It cannot tell an event date from a "posted on" date, so it only skips a page when
nothing on it points to today or later. Anything unclear is kept for the model.
"""

import re
from datetime import date

_YEAR = re.compile(r"(?<!\d)20\d\d(?!\d)")
_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_MONTH = (
    r"(?P<month>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?"
    r"|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?"
)
# The last day of a range is the one captured: "May 7-9, 2026" is 9 May.
_DAY = r"(?:\d{1,2}(?:st|nd|rd|th)?\s*[-–]\s*)?(?P<day>\d{1,2})(?:st|nd|rd|th)?"
_FULL_DATES = [
    re.compile(rf"\b{_MONTH}\s*{_DAY},?\s*(?P<year>20\d\d)\b", re.IGNORECASE),
    re.compile(rf"\b{_DAY}\s+{_MONTH},?\s*(?P<year>20\d\d)\b", re.IGNORECASE),
    re.compile(r"(?<!\d)(?P<year>20\d\d)-(?P<number>\d\d)-(?P<day>\d\d)(?!\d)"),
]
# Addresses hold years that say nothing about the event, such as upload folders.
_ADDRESS = re.compile(r"\]\([^)]*\)|https?://\S+")


def _full_dates(text: str) -> list[date]:
    dates = []
    for pattern in _FULL_DATES:
        for match in pattern.finditer(text):
            parts = match.groupdict()
            month = parts.get("number") or _MONTHS.index(parts["month"][:3].lower()) + 1
            try:
                dates.append(date(int(parts["year"]), int(month), int(parts["day"])))
            except ValueError:  # such as 31 February
                pass
    return dates


def old_link(url: str, title: str, today: date) -> str | None:
    """Why a search result is old, judging by its title and address alone."""
    years = [int(y) for y in _YEAR.findall(f"{title} {url}")]
    if years and max(years) < today.year:
        return f"title or link says {max(years)}"
    return None


def old_page(text: str, today: date) -> str | None:
    """Why a page's text is old, or None if it may hold something upcoming."""
    text = _ADDRESS.sub(" ", text)
    dates = _full_dates(text)
    years = [int(y) for y in _YEAR.findall(text)]
    if dates:
        if max(dates) < today and max(years) <= today.year:
            return f"latest date is {max(dates)}"
    elif years and max(years) < today.year:
        return f"latest year is {max(years)}"
    return None
