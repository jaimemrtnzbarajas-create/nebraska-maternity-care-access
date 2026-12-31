"""Download every raw dataset into data/raw/.

Run with:  uv run python -m src.download            (all sources)
           uv run python -m src.download census_dhc (just one)

Design choices, in plain terms:
- Each source is downloaded *exactly as published* into data/raw/<source>/.
  Cleaning happens later, in a separate step, so we can always go back to the
  original file.
- Every download is logged in data/raw/<source>/manifest.json with the URL,
  the time it was retrieved, and a SHA-256 fingerprint of the file. If a
  publisher quietly changes a file, the fingerprint will change and we'll see.
- Files that already exist are skipped, so re-running is cheap. Delete a file
  (or run `make clean`) to force a fresh download.
- Census API calls need CENSUS_API_KEY, read from the git-ignored .env file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
NE_FIPS = "31"  # Nebraska's state code in Census data
TIMEOUT = 120  # seconds; some files are large

# Female age groups that together make "women of reproductive age" (15-44).
# Same positions in both tables: 15-17, 18-19, 20, 21, 22-24, 25-29, 30-34,
# 35-39, 40-44. Codes checked against the Census variable lists on 2026-12-19.
DHC_FEMALE_15_44 = [f"P12_{i:03d}N" for i in range(30, 39)]
ACS_FEMALE_15_44 = [f"B01001_{i:03d}E" for i in range(30, 39)]
ACS_FEMALE_15_44_MOE = [v[:-1] + "M" for v in ACS_FEMALE_15_44]
ACS_YEAR = 2024  # 2020-2024 ACS 5-year, the newest available on 2026-12-19


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(dest: Path, url: str, note: str = "") -> None:
    """Add or update this file's entry in its folder's manifest.json."""
    manifest_path = dest.parent / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest[dest.name] = {
        "url": url,
        "retrieved_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "sha256": sha256(dest),
        "bytes": dest.stat().st_size,
        "note": note,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")


def fetch_file(url: str, dest: Path, note: str = "") -> None:
    """Download url to dest unless dest already exists."""
    if dest.exists():
        print(f"  skip (exists) {dest.relative_to(RAW.parent.parent)}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"  get  {url}")
    with requests.get(url, stream=True, timeout=TIMEOUT) as r:
        r.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".part")
        with tmp.open("wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    tmp.replace(dest)  # only a complete download gets the real name
    record(dest, url, note)


def census_api(base: str, get: list[str], geo: dict[str, str], dest: Path, note: str) -> None:
    """Query the Census API and save the JSON answer as-is.

    The API answers with a list of rows; the first row is the column names.
    The key is sent as a request parameter but left out of the manifest URL,
    so it never ends up in a file.
    """
    if dest.exists():
        print(f"  skip (exists) {dest.relative_to(RAW.parent.parent)}")
        return
    key = os.environ.get("CENSUS_API_KEY", "").strip()
    if not key:
        sys.exit("CENSUS_API_KEY is missing: copy .env.example to .env and add your key.")
    params = {"get": ",".join(["NAME", *get]), **geo}
    print(f"  get  {base}  {geo}")
    r = requests.get(base, params={**params, "key": key}, timeout=TIMEOUT, allow_redirects=False)
    if r.is_redirect and "invalid_key" in r.headers.get("location", ""):
        sys.exit("The Census rejected CENSUS_API_KEY. New keys can take a few minutes to start working.")
    r.raise_for_status()
    rows = r.json()  # fails loudly if the Census sent an error page instead of data
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(rows) + "\n")
    public_url = requests.Request("GET", base, params=params).prepare().url
    record(dest, public_url, note)


# ---------------------------------------------------------------------------
# Sources (one function each; see data/SOURCES.md for the full entries)
# ---------------------------------------------------------------------------

def census_dhc() -> None:
    """2020 Census DHC: women 15-44 by block group, all of Nebraska."""
    census_api(
        "https://api.census.gov/data/2020/dec/dhc",
        ["P12_001N", *DHC_FEMALE_15_44],
        {"for": "block group:*", "in": f"state:{NE_FIPS} county:* tract:*"},
        RAW / "census_dhc" / "dhc2020_p12_female15_44_blockgroup_ne.json",
        "2020 Census DHC table P12, total population and females 15-44, by block group",
    )


def census_centers() -> None:
    """2020 block group centers of population (where people live within each block group)."""
    fetch_file(
        "https://www2.census.gov/geo/docs/reference/cenpop2020/blkgrp/CenPop2020_Mean_BG31.txt",
        RAW / "census_centers" / "CenPop2020_Mean_BG31.txt",
        "2020 population-weighted centroids, Nebraska block groups",
    )


def census_acs() -> None:
    """ACS 5-year: women 15-44 by county, with margins of error (post-2020 check)."""
    census_api(
        f"https://api.census.gov/data/{ACS_YEAR}/acs/acs5",
        ["B01001_001E", *ACS_FEMALE_15_44, *ACS_FEMALE_15_44_MOE],
        {"for": "county:*", "in": f"state:{NE_FIPS}"},
        RAW / "census_acs" / f"acs5_{ACS_YEAR}_b01001_female15_44_county_ne.json",
        f"ACS 5-year {ACS_YEAR - 4}-{ACS_YEAR} table B01001, females 15-44, by county",
    )


def ne_vital_stats() -> None:
    """Nebraska DHHS annual Vital Statistics Reports, 2012-2016.

    2016 is the last complete report DHHS published. Its county tables for
    low birth weight (15) and preterm birth (S6) already pool 2012-2016, but
    its prenatal care table (13) is 2016 only, so we also need the 2012-2015
    reports to pool prenatal care over the same five years.
    """
    base = "https://dhhs.ne.gov/Vital%20Statistics%20Reports/"
    names = {y: f"Vital%20Statistics%20Report%20{y}.pdf" for y in range(2012, 2016)}
    names[2016] = "Vital%20Stats%20Report%202016.pdf"  # DHHS named this one differently
    for year, name in names.items():
        fetch_file(
            base + name,
            RAW / "ne_vital_stats" / f"Vital_Statistics_Report_{year}.pdf",
            f"{year} annual report; county tables 13 (prenatal care), 15 (birth weight), S6 (preterm)",
        )


def chr_lbw() -> None:
    """County Health Rankings supplemental release (March 2026): low birth weight by county."""
    base = "https://www.countyhealthrankings.org/sites/default/files/media/document/"
    fetch_file(
        base + "analytic_supplement_20260325%5B1%5D.csv",
        RAW / "chr" / "analytic_supplement_20260325.csv",
        "All US counties; low birth weight is measure v037",
    )
    fetch_file(
        base + "Analytic_Dataset_Codebook_Supplemental_Release_20260325%5B1%5D.pdf",
        RAW / "chr" / "Analytic_Dataset_Codebook_Supplemental_Release_20260325.pdf",
        "Codebook: measure definitions, years, suppression",
    )


def cms_pos() -> None:
    """CMS Provider of Services (POS) files: every Medicare-certified hospital,
    with an obstetric-services code (OB_SRVC_CD). December 2012, 2016 and
    2018, and the newest quarter (Q3 2026). URLs come from https://data.cms.gov/data.json.
    """
    base = "https://data.cms.gov/sites/default/files/"
    files = {
        "POS_hospital_2012Q4.csv": "2021-01/POS_OTHER_DEC12_0.csv",
        "POS_hospital_2016Q4.csv": "2021-01/POS_OTHER_DEC16.csv",
        "POS_hospital_2018Q4.csv": "2019-12/POS_OTHER_DEC18.csv",
        "POS_hospital_2026Q3.csv": "2026-10/e5a8afbb-a1f4-4d3b-bdb9-3968e194da0e/Hospital_and_other.DATA.Q3_2026.csv",
    }
    for name, path in files.items():
        fetch_file(base + path, RAW / "cms_pos" / name, "Provider of Services File - Hospital & Non-Hospital Facilities")


def cms_maternal() -> None:
    """CMS Maternal Health measures by hospital, calendar year 2025, and CMS's footnote key.
    Found through https://data.cms.gov/provider-data/dataset/nrdb-3fcy.
    """
    base = "https://data.cms.gov/provider-data/sites/default/files/resources/"
    fetch_file(
        base + "a4ec69ec51849447e9631f61f696f938_1793289945/Maternal_Health-Hospital_2.csv",
        RAW / "cms_maternal" / "Maternal_Health-Hospital.csv",
        "Maternal Health - Hospital (Care Compare), data for 2025-01-01 to 2025-12-31",
    )
    fetch_file(
        base + "f29bb7c812e242f6edfef0a4b7d0eaca_1760630713/Footnote_Crosswalk.csv",
        RAW / "cms_maternal" / "Footnote_Crosswalk.csv",
        "Meaning of the footnote numbers",
    )


def ne_birth_facilities() -> None:
    """Nebraska DHHS list of birthing facilities, revised August 2018 (one-page PDF)."""
    fetch_file(
        "https://dhhs.ne.gov/EHDIEarly%20Hearing%20Detection%20and%20Intervention/"
        "NEBRASKA%20BIRTH%20FACILITIES%20SCREENING%20TYPE%2008-2018.pdf",
        RAW / "ne_birth_facilities" / "Nebraska_Birthing_Facilities_2018-08.pdf",
        "Early Hearing Detection and Intervention program: city, facility, screening type",
    )


def county_adjacency() -> None:
    """Census county adjacency file: used to list out-of-state counties that touch Nebraska."""
    fetch_file(
        "https://www2.census.gov/geo/docs/reference/county_adjacency/county_adjacency2023.txt",
        RAW / "census_adjacency" / "county_adjacency2023.txt",
        "Pipe-delimited: county, county GEOID, neighbor, neighbor GEOID",
    )


# Nebraska plus the six states that border it: CO, IA, KS, MO, SD, WY.
BORDER_STATES = {"31": "NE", "08": "CO", "19": "IA", "20": "KS", "29": "MO", "46": "SD", "56": "WY"}


def tiger_landmarks() -> None:
    """Census TIGER/Line 2024 point and area landmarks for Nebraska and its neighbors.
    Hospitals are landmarks with feature code K1231. Used only to place hospitals
    whose street address the Census geocoder can't match.
    """
    base = "https://www2.census.gov/geo/tiger/TIGER2024/"
    for fips in BORDER_STATES:
        for kind in ("POINTLM", "AREALM"):
            name = f"tl_2024_{fips}_{kind.lower()}.zip"
            fetch_file(base + f"{kind}/{name}", RAW / "tiger_landmarks" / name, f"TIGER/Line 2024 {kind}")


def gazetteer_places() -> None:
    """Census 2024 Gazetteer: an internal point for every city, town and CDP.
    The last-resort location for a hospital: the center of its town.
    """
    fetch_file(
        "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip",
        RAW / "census_gazetteer" / "2024_Gaz_place_national.zip",
        "Tab-delimited place list with INTPTLAT/INTPTLONG",
    )


# Pinned date, so every run uses the same roads. Geofabrik has kept the January 1
# file of every year since 2014, while most other dated files get removed.
OSM_DATE = "260101"
OSM_STATES = ["nebraska", "colorado", "iowa", "kansas", "missouri", "south-dakota", "wyoming"]


def osm_roads() -> None:
    """OpenStreetMap roads for Nebraska and its six neighbors, from Geofabrik (large files)."""
    for state in OSM_STATES:
        name = f"{state}-{OSM_DATE}.osm.pbf"
        fetch_file(
            f"https://download.geofabrik.de/north-america/us/{name}",
            RAW / "osm" / name,
            "OpenStreetMap extract, as of January 1, 2026",
        )


SOURCES = {
    "census_dhc": census_dhc,
    "census_centers": census_centers,
    "census_acs": census_acs,
    "ne_vital_stats": ne_vital_stats,
    "chr_lbw": chr_lbw,
    "cms_pos": cms_pos,
    "cms_maternal": cms_maternal,
    "ne_birth_facilities": ne_birth_facilities,
    "county_adjacency": county_adjacency,
    "tiger_landmarks": tiger_landmarks,
    "gazetteer_places": gazetteer_places,
    "osm_roads": osm_roads,
}


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sources", nargs="*", help=f"any of {', '.join(SOURCES)} (default: all)")
    names = parser.parse_args().sources or list(SOURCES)
    unknown = [n for n in names if n not in SOURCES]
    if unknown:
        parser.error(f"unknown source(s): {', '.join(unknown)}")
    for name in names:
        print(f"[{name}]")
        SOURCES[name]()


if __name__ == "__main__":
    main()
