"""Build the list of hospitals that delivered babies in 2012-2016.

Run with:  uv run python -m src.hospitals

The method (chosen in Phase 4; reasons in docs/decisions/phase4-hospitals.md):

1. Candidates come from CMS's Provider of Services (POS) files for December
   2012 and December 2016: general acute-care and Critical Access Hospitals
   in Nebraska and in the 40 out-of-state counties that touch Nebraska.
   POS has an obstetric-services code (OB_SRVC_CD): 0 = not provided,
   1 = provided by staff, 2 = under arrangement, 3 = both.
2. For Nebraska, each hospital is checked against the state's own count of
   births *happening* in its town (or in its county, for small towns) in each
   year (Vital Statistics Report Table 4). A hospital counts as delivering in a
   year only if CMS flags obstetrics AND that place had at least 10 births.
   A real labor and delivery unit has dozens or hundreds of births a year;
   a handful of births can be home births or emergencies.
3. Out-of-state hospitals have no Nebraska birth counts, so they rest on the
   CMS flag alone: delivering if flagged in both 2012 and 2016, "uncertain" if
   only one.

Every row carries the URLs of the sources it rests on. Coordinates come from
src/geocode.py (Census Geocoder, then data/manual/hospital_location_fixes.csv).
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from src.geocode import geocode_hospitals

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANUAL = ROOT / "data" / "manual"
OUT = ROOT / "data" / "processed"

MIN_BIRTHS = 10  # births in a year at the hospital's location to count as delivering
YEARS = list(range(2012, 2017))
POS_URLS = {
    2012: "https://data.cms.gov/sites/default/files/2021-01/POS_OTHER_DEC12_0.csv",
    2016: "https://data.cms.gov/sites/default/files/2021-01/POS_OTHER_DEC16.csv",
}
TABLE4_URLS = ("https://dhhs.ne.gov/Vital%20Statistics%20Reports/Vital%20Statistics%20Report%202014.pdf; "
               "https://dhhs.ne.gov/Vital%20Statistics%20Reports/Vital%20Stats%20Report%202016.pdf (Table 4)")
# POS hospital subtypes we keep: 01 = short-term acute care, 11 = Critical Access Hospital.
# (Psychiatric, rehab, long-term care and children's hospitals don't run L&D units.)
KEEP_SUBTYPES = {"01", "11"}
OB_YES = {"1", "3"}


def norm(s: str) -> str:
    """'O' Neill' -> 'oneill', 'Mccook' -> 'mccook': for matching town names across files."""
    return re.sub(r"[^a-z]", "", str(s).lower())


def ring_counties() -> set[str]:
    adj = pd.read_csv(RAW / "census_adjacency" / "county_adjacency2023.txt", sep="|",
                      dtype=str, encoding="latin-1")
    adj.columns = ["county", "geoid", "neighbor", "neighbor_geoid"]
    ring = adj[adj["geoid"].str.startswith("31") & ~adj["neighbor_geoid"].str.startswith("31")]
    return set(ring["neighbor_geoid"])


def pos(quarter: str, ring: set[str]) -> pd.DataFrame:
    """Active general and Critical Access Hospitals in the CMS file for a quarter, e.g. "2016Q4"."""
    cols = ["PRVDR_NUM", "FAC_NAME", "ST_ADR", "CITY_NAME", "STATE_CD", "ZIP_CD", "FIPS_STATE_CD",
            "FIPS_CNTY_CD", "PRVDR_CTGRY_CD", "PRVDR_CTGRY_SBTYP_CD", "PGM_TRMNTN_CD", "OB_SRVC_CD", "BED_CNT"]
    df = pd.read_csv(RAW / "cms_pos" / f"POS_hospital_{quarter}.csv", dtype=str,
                     encoding="latin-1", usecols=cols).fillna("")
    df["county_fips"] = df["FIPS_STATE_CD"].str.zfill(2) + df["FIPS_CNTY_CD"].str.zfill(3)
    keep = (
        (df["PRVDR_CTGRY_CD"].str.lstrip("0") == "1")
        & df["PRVDR_CTGRY_SBTYP_CD"].isin(KEEP_SUBTYPES)
        & (df["PGM_TRMNTN_CD"] == "00")  # 00 = active provider
        & (df["county_fips"].str.startswith("31") | df["county_fips"].isin(ring))
    )
    return df[keep]


def location_births(h: pd.DataFrame, places: pd.DataFrame) -> pd.DataFrame:
    """For each Nebraska hospital, find the Table 4 place whose births it should explain."""
    towns = places[places["kind"] == "town"].assign(key=lambda d: d["place"].map(norm))
    town_keys = set(zip(towns["county_fips"], towns["key"]))
    counties_with_towns = set(towns["county_fips"])

    def place_for(row):
        if (row["county_fips"], norm(row["city"])) in town_keys:
            return "town", norm(row["city"])
        if row["county_fips"] in counties_with_towns:
            return "balance", "balance"
        return "county", "county"

    h[["place_kind", "place_key"]] = h.apply(lambda r: pd.Series(place_for(r)), axis=1)
    p = places.assign(place_key=lambda d: d["place"].map(norm).where(d["kind"] == "town", d["kind"]))
    wide = p.pivot_table(index=["county_fips", "kind", "place_key"], columns="year",
                         values="births_occurring", aggfunc="sum").reset_index()
    wide.columns = ["county_fips", "place_kind", "place_key", *[f"births_at_location_{y}" for y in YEARS]]
    return h.merge(wide, on=["county_fips", "place_kind", "place_key"], how="left", validate="many_to_one")


def build() -> pd.DataFrame:
    ring = ring_counties()
    p12, p16 = pos("2012Q4", ring), pos("2016Q4", ring)
    both = p12.merge(p16, on="PRVDR_NUM", how="outer", suffixes=("_2012", "_2016"))

    def pick(col):  # prefer the 2016 record for names and addresses
        return both[f"{col}_2016"].where(both[f"{col}_2016"].notna(), both[f"{col}_2012"])

    h = pd.DataFrame({
        "ccn": both["PRVDR_NUM"],
        "name": pick("FAC_NAME").str.title(),
        "address": pick("ST_ADR").str.title(),
        "city": pick("CITY_NAME").str.title(),
        "state": pick("STATE_CD"),
        "zip": pick("ZIP_CD").str[:5],
        "county_fips": pick("county_fips"),
        "hospital_type": pick("PRVDR_CTGRY_SBTYP_CD").map({"01": "short-term acute", "11": "critical access"}),
        "pos_ob_2012": both["OB_SRVC_CD_2012"].fillna("not in file"),
        "pos_ob_2016": both["OB_SRVC_CD_2016"].fillna("not in file"),
    })
    h["cms_flag_any"] = h["pos_ob_2012"].isin(OB_YES) | h["pos_ob_2016"].isin(OB_YES)

    places = pd.read_csv(OUT / "ne_births_by_place_2012_2016.csv", dtype={"county_fips": str})
    ne = location_births(h[h["state"] == "NE"].copy(), places)
    # How many CMS-flagged hospitals share each location? If more than one, the
    # births can't be split between them, so we say so in the evidence column.
    ne["flagged_at_location"] = ne.groupby(["county_fips", "place_kind", "place_key"])["cms_flag_any"].transform("sum")

    def ne_status(r):
        years = [y for y in YEARS if r["cms_flag_any"] and r[f"births_at_location_{y}"] >= MIN_BIRTHS]
        if not r["cms_flag_any"]:
            evidence = "CMS: no obstetric services in 2012 or 2016"
            if r["flagged_at_location"] > 0:
                # e.g. Winnebago and Pender share Thurston County's county-level count.
                evidence += ("; births at its location are counted with the CMS-flagged hospital"
                             " in the same place")
            elif max(r[f"births_at_location_{y}"] for y in YEARS) >= MIN_BIRTHS:
                evidence += "; REVIEW: its location had 10+ births but no CMS-flagged hospital"
            return "not delivering", "", evidence
        where = {"town": f"in {r['city']}", "balance": "in the rest of the county outside its large towns",
                 "county": "in the county"}[r["place_kind"]]
        counts = ", ".join(f"{y}: {int(r[f'births_at_location_{y}'])}" for y in YEARS)
        shared = (f" Shared by {int(r['flagged_at_location'])} CMS-flagged hospitals, so not attributable to one."
                  if r["flagged_at_location"] > 1 else "")
        evidence = f"CMS obstetric flag; births occurring {where} ({counts}).{shared}"
        if len(years) == 5:
            return "delivering all 5 years", ";".join(map(str, years)), evidence
        if years:
            return "delivering some years", ";".join(map(str, years)), evidence
        return "flagged by CMS but no births recorded", "", evidence

    ne[["status_2012_2016", "years_delivering", "evidence"]] = ne.apply(lambda r: pd.Series(ne_status(r)), axis=1)

    oos = h[h["state"] != "NE"].copy()
    f12, f16 = oos["pos_ob_2012"].isin(OB_YES), oos["pos_ob_2016"].isin(OB_YES)
    oos["status_2012_2016"] = "not delivering"
    oos.loc[f12 & f16, "status_2012_2016"] = "delivering (CMS only)"
    oos.loc[f12 ^ f16, "status_2012_2016"] = "uncertain (CMS flag changed 2012-2016)"
    oos["years_delivering"] = oos["status_2012_2016"].map({"delivering (CMS only)": ";".join(map(str, YEARS))}).fillna("")
    oos["evidence"] = "CMS obstetric flag only (no Nebraska birth counts for out-of-state hospitals)"

    out = pd.concat([ne, oos], ignore_index=True)
    out["source_url"] = (POS_URLS[2012] + "; " + POS_URLS[2016]
                         + out["state"].eq("NE").map({True: "; " + TABLE4_URLS, False: ""}))
    keep = ["ccn", "name", "address", "city", "state", "zip", "county_fips", "hospital_type",
            "pos_ob_2012", "pos_ob_2016", *[f"births_at_location_{y}" for y in YEARS],
            "status_2012_2016", "years_delivering", "evidence", "source_url"]
    out = out[keep].sort_values(["state", "city", "name"])
    for y in YEARS:
        out[f"births_at_location_{y}"] = out[f"births_at_location_{y}"].astype("Int64")
    return out


def main() -> None:
    out = geocode_hospitals(build(), "hospitals_2012_2016")
    out.to_csv(OUT / "hospitals_2012_2016.csv", index=False)
    print(f"  wrote hospitals_2012_2016.csv ({len(out)} hospitals)")
    print(out.groupby(["state", "status_2012_2016"]).size().to_string())


if __name__ == "__main__":
    main()
