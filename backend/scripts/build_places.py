"""Build app/data/cities.tsv.gz from GeoNames (https://www.geonames.org, CC BY 4.0).

Download cities5000.zip, admin1CodesASCII.txt and countryInfo.txt from
https://download.geonames.org/export/dump/ into one folder, then from backend/:

    .venv\\Scripts\\python -m scripts.build_places <that folder>
"""

import gzip
import io
import sys
import zipfile
from pathlib import Path

from app.countries import COUNTRIES

OUTPUT = Path(__file__).resolve().parent.parent / "app" / "data" / "cities.tsv.gz"

# Where GeoNames' country name differs from the one Tavily expects.
TAVILY_NAMES = {
    "BA": "bosnia and herzegovina",
    "CG": "congo",
    "CV": "cape verde",
    "CZ": "czech republic",
    "GM": "gambia",
    "NL": "netherlands",
    "TR": "turkey",
    "TT": "trinidad and tobago",
}


def rows(text: str):
    return (line.split("\t") for line in text.splitlines() if line and not line.startswith("#"))


def main(source: Path) -> None:
    read = lambda name: (source / name).read_text(encoding="utf-8")
    countries = {r[0]: TAVILY_NAMES.get(r[0], r[4].strip().lower()) for r in rows(read("countryInfo.txt"))}
    provinces = {r[0]: r[1] for r in rows(read("admin1CodesASCII.txt"))}
    with zipfile.ZipFile(source / "cities5000.zip") as archive:
        cities = list(rows(archive.read("cities5000.txt").decode("utf-8")))

    # Largest first, so search results come out in a useful order.
    cities.sort(key=lambda r: int(r[14] or 0), reverse=True)
    out = io.StringIO()
    used = set()
    for r in cities:
        country = countries.get(r[8])
        # PPLX is a district of another city, not a city.
        if not country or r[7] == "PPLX":
            continue
        used.add(country)
        province = provinces.get(f"{r[8]}.{r[10]}", "")
        # Columns: id, name, province, country, other spellings (comma separated).
        others = ",".join(x for x in [r[2], r[3]] if x)
        out.write("\t".join([r[0], r[1], province, country, others]) + "\n")

    OUTPUT.write_bytes(gzip.compress(out.getvalue().encode("utf-8"), mtime=0))
    print(f"{out.getvalue().count(chr(10))} cities in {len(used)} countries")
    print("Tavily countries with no city:", sorted(COUNTRIES - used))
    print("Countries Tavily does not list:", sorted(used - COUNTRIES))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
