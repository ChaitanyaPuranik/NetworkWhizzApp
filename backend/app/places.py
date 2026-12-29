"""World city search over app/data/cities.tsv.gz (see scripts/build_places.py)."""

import gzip
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

DATA = Path(__file__).resolve().parent / "data" / "cities.tsv.gz"


class City(NamedTuple):
    id: int
    name: str
    province: str
    country: str


def _fold(text: str) -> str:
    """Lower case without accents, so "montreal" finds "Montréal"."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


@lru_cache(maxsize=1)
def _load():
    by_id: dict[int, City] = {}
    # Per country, largest city first: (city, folded name, folded other spellings).
    by_country: dict[str, list[tuple[City, str, str]]] = {}
    with gzip.open(DATA, "rt", encoding="utf-8", newline="\n") as file:
        for line in file:
            id_, name, province, country, others = line.rstrip("\n").split("\t")
            city = City(int(id_), name, province, country)
            by_id[city.id] = city
            by_country.setdefault(country, []).append((city, _fold(name), "," + _fold(others)))
    return by_id, by_country


def countries() -> list[str]:
    return sorted(_load()[1])


def get_city(city_id: int) -> City | None:
    return _load()[0].get(city_id)


def search_cities(country: str, query: str, limit: int = 20) -> list[City]:
    """Cities whose name, or another spelling of it, starts with `query`."""
    wanted = _fold(query.strip())
    if not wanted:
        return []
    by_name: list[City] = []
    by_other: list[City] = []
    for city, name, others in _load()[1].get(country, []):
        if name.startswith(wanted):
            by_name.append(city)
        elif "," + wanted in others:
            by_other.append(city)
    return (by_name + by_other)[:limit]
