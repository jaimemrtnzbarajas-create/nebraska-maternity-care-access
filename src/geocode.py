"""Turn hospital street addresses into map coordinates (longitude, latitude).

Used by src/hospitals.py. Three steps, best first:

1. Census Geocoder (batch). The free U.S. Census Bureau service matches each
   street address to its own road map. P.O. boxes and suite numbers are
   removed first, because they confuse the matcher. Only a single, unambiguous
   match ("Match") is accepted.
2. data/manual/hospital_location_fixes.csv, for addresses that step 1 can't
   match (often new roads or highway addresses). Each row names one of:
     address      a corrected address, sent through step 1 instead
     landmark     a hospital landmark in Census TIGER/Line, named in the
                  form "state FIPS|landmark name" (must match exactly one)
     town_center  a Census place (city/town) GEOID; the hospital is put at the
                  town's internal point. Approximate: used only when nothing
                  better exists, and it is flagged as such.
3. Anything still unplaced is left blank and printed, never guessed.

The geocoder's raw request and answer are saved under data/raw/census_geocoder/
so a rerun with the same addresses doesn't call the service again.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from pathlib import Path

import pandas as pd
import requests
import shapefile  # pyshp: reads the TIGER/Line landmark shapefiles

from src.download import record

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
FIXES = ROOT / "data" / "manual" / "hospital_location_fixes.csv"
GEOCODER = "https://geocoding.geo.census.gov/geocoder/locations/addressbatch"
HOSPITAL_MTFCC = "K1231"  # TIGER feature code for hospitals


def clean_address(a: str) -> str:
    """'P O Box 100, 100 Hospital Drive' -> '100 Hospital Drive'."""
    box = r"(?i)\b(p\.?\s?o\.?|post office)\s*box\s*\d+"
    parts = [p.strip() for p in str(a).split(",")]
    parts = [p for p in parts if not re.fullmatch(box, p) and not re.match(r"(?i)(ste|suite|bldg)\b", p)]
    return re.sub(r"\s+", " ", re.sub(box, "", ", ".join(parts))).strip(" ,")


def batch_geocode(df: pd.DataFrame, tag: str) -> pd.DataFrame:
    """df has id, address, city, state, zip. Returns id, lon, lat, matched_address."""
    folder = RAW / "census_geocoder"
    folder.mkdir(parents=True, exist_ok=True)
    req, resp = folder / f"{tag}_request.csv", folder / f"{tag}_response.csv"
    body = df[["id", "address", "city", "state", "zip"]].to_csv(index=False, header=False)
    if not (req.exists() and resp.exists() and req.read_text() == body):
        print(f"  geocoding {len(df)} addresses with the Census Geocoder")
        r = requests.post(GEOCODER, data={"benchmark": "Public_AR_Current"},
                          files={"addressFile": ("addresses.csv", body)}, timeout=300)
        r.raise_for_status()
        req.write_text(body)
        resp.write_text(r.text)
        record(resp, GEOCODER + "?benchmark=Public_AR_Current", f"Batch answer for {req.name}")
    rows = []
    for line in csv.reader(io.StringIO(resp.read_text())):
        if len(line) >= 6 and line[2] == "Match":
            lon, lat = map(float, line[5].split(","))
            rows.append({"id": line[0], "lon": lon, "lat": lat, "matched_address": line[4],
                         "match_type": line[3]})
    return pd.DataFrame(rows, columns=["id", "lon", "lat", "matched_address", "match_type"])


def hospital_landmarks() -> pd.DataFrame:
    """Every hospital landmark (point or area) in the TIGER files for NE and its neighbors."""
    rows = []
    for z in sorted((RAW / "tiger_landmarks").glob("*.zip")):
        zf = zipfile.ZipFile(z)
        base = next(n[:-4] for n in zf.namelist() if n.endswith(".shp"))
        r = shapefile.Reader(shp=io.BytesIO(zf.read(base + ".shp")), dbf=io.BytesIO(zf.read(base + ".dbf")))
        fields = [f[0] for f in r.fields[1:]]
        for sr in r.iterShapeRecords():
            rec = dict(zip(fields, sr.record, strict=True))
            if rec["MTFCC"] != HOSPITAL_MTFCC:
                continue
            if "INTPTLON" in rec:  # area landmark: use its internal point
                lon, lat = float(rec["INTPTLON"]), float(rec["INTPTLAT"])
            else:
                lon, lat = sr.shape.points[0]
            rows.append({"key": f"{rec['STATEFP']}|{rec['FULLNAME']}", "lon": lon, "lat": lat, "file": z.name})
    return pd.DataFrame(rows)


def town_centers() -> pd.DataFrame:
    with zipfile.ZipFile(RAW / "census_gazetteer" / "2024_Gaz_place_national.zip") as zf:
        name = next(n for n in zf.namelist() if n.endswith(".txt"))
        g = pd.read_csv(zf.open(name), sep="\t", dtype={"GEOID": str})
    g.columns = g.columns.str.strip()
    return g[["GEOID", "NAME", "INTPTLONG", "INTPTLAT"]]


def geocode_hospitals(h: pd.DataFrame, tag: str) -> pd.DataFrame:
    """Add lon, lat, geocode_method and geocode_detail columns to a hospital table (keyed by ccn)."""
    fixes = pd.read_csv(FIXES, dtype=str)
    unknown = set(fixes["ccn"]) - set(h["ccn"])
    fixes = fixes[fixes["ccn"].isin(h["ccn"])]
    alt = fixes[fixes["method"] == "address"].set_index("ccn")["value"]

    q = pd.DataFrame({"id": h["ccn"], "address": h["address"].map(clean_address),
                      "city": h["city"], "state": h["state"], "zip": h["zip"]})
    # A corrected address replaces the original; it is a full one-line address.
    q.loc[q["id"].isin(alt.index), ["address", "city", "state", "zip"]] = ""
    q.loc[q["id"].isin(alt.index), "address"] = q["id"].map(alt)
    geo = batch_geocode(q, tag).set_index("id")

    out = h.copy()
    out["lon"] = out["ccn"].map(geo["lon"])
    out["lat"] = out["ccn"].map(geo["lat"])
    out["geocode_method"] = out["lon"].notna().map({True: "census geocoder (street address)", False: ""})
    out["geocode_detail"] = out["ccn"].map(geo["matched_address"]).fillna("")
    out.loc[out["ccn"].isin(alt.index) & out["lon"].notna(), "geocode_method"] = (
        "census geocoder (corrected address, see data/manual/hospital_location_fixes.csv)")

    lm = hospital_landmarks().set_index("key")
    towns = town_centers().set_index("GEOID")
    for _, f in fixes[fixes["method"] != "address"].iterrows():
        i = out.index[out["ccn"] == f["ccn"]][0]
        if pd.notna(out.at[i, "lon"]):
            continue  # the geocoder matched after all; keep the street-level result
        if f["method"] == "landmark":
            hits = lm.loc[[f["value"]]] if f["value"] in lm.index else lm.iloc[0:0]
            if len(hits) != 1:
                raise SystemExit(f"landmark '{f['value']}' for {f['ccn']} matched {len(hits)} features")
            out.loc[i, ["lon", "lat"]] = hits.iloc[0][["lon", "lat"]].to_numpy()
            out.loc[i, ["geocode_method", "geocode_detail"]] = [
                "census TIGER/Line hospital landmark", f"{f['value']} ({hits.iloc[0]['file']})"]
        elif f["method"] == "town_center":
            t = towns.loc[f["value"]]
            out.loc[i, ["lon", "lat"]] = [t["INTPTLONG"], t["INTPTLAT"]]
            out.loc[i, ["geocode_method", "geocode_detail"]] = [
                "approximate: town center (Census Gazetteer)", f"{t['NAME']} (GEOID {f['value']})"]
        else:
            raise SystemExit(f"unknown method '{f['method']}' in {FIXES.name}")

    missing = out[out["lon"].isna()]
    if unknown:
        print(f"  note: {len(unknown)} fix rows are for hospitals not in this list")
    print(f"  geocoded {out['lon'].notna().sum()} of {len(out)} hospitals "
          f"({out['geocode_method'].str.startswith('approximate').sum()} approximate)")
    for _, r in missing.iterrows():
        print(f"  NOT PLACED: {r['ccn']} {r['name']}, {r['city']} {r['state']}")
    return out
