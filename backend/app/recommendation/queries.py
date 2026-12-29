"""Turns a profile into the short web searches sent to Tavily. No AI involved.

Only the city, career field, career stage, topics, companies and event format are
used. Name, college, past experience and goals never leave the app from here.
"""

from typing import NamedTuple
from ..countries import COUNTRIES
from ..schemas import Profile

MAX_TOPIC_QUERIES = 4 # Most topics searched in one run. Each search costs one Tavily credit.


MAX_COMPANY_QUERIES = 2 # Most companies searched in one run.

MAX_TERM_LENGTH = 60 # Longest topic, field, city or company name put into a search.

CAREER_FAIR = "career fair"

EVENT_TYPES = {
    "student": (CAREER_FAIR, "hackathon", "networking meetup"),
    "early": ("networking meetup", "hackathon", CAREER_FAIR),
    "mid": ("networking meetup", "conference", "hackathon"),
    "senior": ("conference", "networking meetup"),
}
# Used when the profile has no career stage.
DEFAULT_EVENT_TYPES = ("networking meetup", "conference")


# One search to send to Tavily.
class SearchQuery(NamedTuple):
    # The words to search for.
    text: str
    # Tavily's `country` parameter; None searches without it.
    country: str | None


# Tidies one piece of profile text before it goes into a search.
def _clean(term: str) -> str:
    # split() + join() removes extra spaces. Lower case so two users asking for the
    # same thing produce the same search. Then cut to the length limit, and strip
    # any space left at the end by the cut.
    return " ".join(term.split()).lower()[:MAX_TERM_LENGTH].strip()


# Picks which items to use when there are too many to use all at once.
def _take(items: list[str], count: int, turn: int) -> list[str]:
    """`count` items, moving further along the list on each turn."""
    # Nothing to pick from (this also avoids dividing by zero below).
    if not items:
        return []
    # Turn 0 starts at the first item, turn 1 starts `count` items later, and so on.
    start = turn * count
    # Collect up to `count` items; `%` wraps back to the start of the list.
    return [items[(start + i) % len(items)] for i in range(min(count, len(items)))]


# Builds the list of searches for one profile.
def build_queries(profile: Profile, turn: int = 0) -> list[SearchQuery]:
    """`turn` rotates through topics and companies that did not fit last time."""
    # True only for "online"; "in_person" and "either" both search the city.
    online = profile.event_format == "online"
    # "toronto, ontario". `region` holds the city. Empty parts are skipped.
    city = ", ".join(_clean(p) for p in (profile.region, profile.province) if p)
    # The career field, or "" if there is none.
    field = _clean(profile.career_field or "")
    # Without a field, or without a city for a local search, there is nothing to ask.
    if not field or not (online or profile.region):
        return []

    # Send a country only for local searches, and only one Tavily knows.
    country = None if online or profile.country not in COUNTRIES else profile.country
    # The ending of every search.
    where = "online" if online else f"in {city}"

    # Clean the topics, drop blanks, and remove duplicates keeping their order
    # (dict keys are unique and ordered). With no topics, use the career field.
    all_topics = list(dict.fromkeys(t for t in map(_clean, profile.topics) if t)) or [field]
    # The topics for this run.
    topics = _take(all_topics, MAX_TOPIC_QUERIES, turn)
    # The event types for this career stage.
    types = EVENT_TYPES.get(profile.career_stage or "", DEFAULT_EVENT_TYPES)
    # Only these types are paired with topics.
    topic_types = [t for t in types if t != CAREER_FAIR]
    # Enough pairs to use every topic and every type once, within the limit.
    pairs = min(max(len(topics), len(topic_types)), MAX_TOPIC_QUERIES)
    # Pair them up; `%` repeats the shorter list.
    texts = [
        f"{topics[i % len(topics)]} {topic_types[i % len(topic_types)]} {where}"
        for i in range(pairs)
    ]
    # The career fair search is extra, so that it never takes a topic's place.
    if CAREER_FAIR in types:
        # Put it where its relevance for this stage says it belongs.
        texts.insert(types.index(CAREER_FAIR), f"{field} {CAREER_FAIR} {where}")

    # Clean the companies, drop blanks and duplicates.
    companies = list(dict.fromkeys(c for c in map(_clean, profile.interested_companies) if c))
    # Add one search for each of the companies picked for this run.
    texts += [f"{c} events {where}" for c in _take(companies, MAX_COMPANY_QUERIES, turn)]

    # Remove repeated searches and attach the country to each one.
    return [SearchQuery(text, country) for text in dict.fromkeys(texts)]
