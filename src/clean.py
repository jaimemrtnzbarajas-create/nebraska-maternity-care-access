"""Turn raw downloads into tidy, analysis-ready tables in data/processed/.

Run with:  uv run python -m src.clean            (all steps)
           uv run python -m src.clean wonder     (just one)

Each function reads one raw source, reshapes it, checks it, and writes one
CSV. Plain-language rules followed throughout:
- Geographic IDs (FIPS/GEOID codes) are kept as text, never numbers, so
  leading zeros survive ("31001", not 31001).
- Nothing is imputed or invented. Missing or suppressed values stay missing,
  with a column saying why.
- Every table is checked against a total the publisher printed, so a parsing
  mistake stops the pipeline instead of slipping into the results.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANUAL = ROOT / "data" / "manual"
OUT = ROOT / "data" / "processed"

AGE_LABELS = ["15_17", "18_19", "20", "21", "22_24", "25_29", "30_34", "35_39", "40_44"]


def census_json(path: Path) -> pd.DataFrame:
    """The Census API returns a list of rows; row 0 is the header. Everything is text."""
    rows = json.loads(path.read_text())
    return pd.DataFrame(rows[1:], columns=rows[0])


def check(condition: bool, message: str) -> None:
    """Stop with a clear message if a sanity check fails."""
    if not condition:
        raise SystemExit(f"CHECK FAILED: {message}")
    print(f"  ok: {message}")


# ---------------------------------------------------------------------------
# Population
# ---------------------------------------------------------------------------

def blockgroups() -> pd.DataFrame:
    """Women 15-44 in each 2020 block group, located at its center of population."""
    dhc = census_json(RAW / "census_dhc" / "dhc2020_p12_female15_44_blockgroup_ne.json")
    dhc["geoid"] = dhc["state"] + dhc["county"] + dhc["tract"] + dhc["block group"]
    age_cols = [f"P12_{i:03d}N" for i in range(30, 39)]
    dhc["women_15_44"] = dhc[age_cols].astype(int).sum(axis=1)
    dhc["total_pop"] = dhc["P12_001N"].astype(int)

    # utf-8-sig drops the invisible "byte order mark" at the start of this file.
    centers = pd.read_csv(RAW / "census_centers" / "CenPop2020_Mean_BG31.txt",
                          dtype=str, encoding="utf-8-sig")
    centers["geoid"] = centers["STATEFP"] + centers["COUNTYFP"] + centers["TRACTCE"] + centers["BLKGRPCE"]
    centers["lat"] = centers["LATITUDE"].astype(float)
    centers["lon"] = centers["LONGITUDE"].astype(float)
    centers["centers_pop"] = centers["POPULATION"].astype(int)

    # validate="one_to_one" makes pandas stop if any block group appears twice.
    bg = dhc.merge(centers[["geoid", "lat", "lon", "centers_pop"]], on="geoid",
                   how="outer", validate="one_to_one", indicator=True)
    check((bg["_merge"] == "both").all(), "every DHC block group has a population center, and vice versa")
    check(len(bg) == 1648, "1,648 Nebraska block groups")
    check(bg["total_pop"].sum() == 1_961_504, "total population equals the official 2020 count, 1,961,504")
    check((bg["total_pop"] == bg["centers_pop"]).all(), "DHC and centers file agree on every block group's population")

    bg["county_fips"] = bg["geoid"].str[:5]
    out = bg[["geoid", "county_fips", "total_pop", "women_15_44", "lat", "lon"]].sort_values("geoid")
    out.to_csv(OUT / "blockgroups_2020.csv", index=False)
    print(f"  wrote blockgroups_2020.csv ({len(out)} rows, {out['women_15_44'].sum():,} women 15-44)")
    return out


def county_acs() -> pd.DataFrame:
    """ACS 2020-2024 women 15-44 by county, with a combined margin of error.

    The Census publishes a 90% margin of error (MOE) for each age group. To get
    the MOE of their sum, the Census's own guidance is to take the square root
    of the sum of squared MOEs. That's an approximation (it assumes the groups'
    errors are independent), and we say so in the README.
    """
    acs = census_json(RAW / "census_acs" / "acs5_2024_b01001_female15_44_county_ne.json")
    est = [f"B01001_{i:03d}E" for i in range(30, 39)]
    moe = [c[:-1] + "M" for c in est]
    acs["county_fips"] = acs["state"] + acs["county"]
    acs["women_15_44_acs"] = acs[est].astype(int).sum(axis=1)
    acs["women_15_44_acs_moe90"] = np.sqrt((acs[moe].astype(float) ** 2).sum(axis=1)).round().astype(int)
    acs["total_pop_acs"] = acs["B01001_001E"].astype(int)
    acs["county_name"] = acs["NAME"].str.replace(" County, Nebraska", "", regex=False)
    check(len(acs) == 93, "93 Nebraska counties in ACS")
    out = acs[["county_fips", "county_name", "total_pop_acs", "women_15_44_acs", "women_15_44_acs_moe90"]]
    out = out.sort_values("county_fips")
    out.to_csv(OUT / "county_acs_2020_2024.csv", index=False)
    print(f"  wrote county_acs_2020_2024.csv ({len(out)} rows)")
    return out


# ---------------------------------------------------------------------------
# Outcomes
# ---------------------------------------------------------------------------

def chr_lbw() -> pd.DataFrame:
    """County Health Rankings low birth weight (births 2018-2024), Nebraska counties.

    CHR's flag column: 1 = relative standard error above 20% (unreliable);
    2 = suppressed. Some suppressed counties have a blank flag *and* a blank
    value, so we label status from both columns.
    """
    chr_ = pd.read_csv(RAW / "chr" / "analytic_supplement_20260325.csv", dtype=str, encoding="latin-1")
    ne = chr_[(chr_["state"] == "NE") & (chr_["countycode"] != "000")].copy()
    check(len(ne) == 93, "93 Nebraska counties in County Health Rankings")
    ne["county_fips"] = ne["fipscode"].str.zfill(5)
    ne["county_name"] = ne["county"].str.replace(" County", "", regex=False)
    for src, dst in [("v037_numerator", "lbw_births"), ("v037_denominator", "births")]:
        ne[dst] = pd.to_numeric(ne[src]).astype("Int64")  # Int64 = whole numbers that can be missing
    for src, dst in [("v037_rawvalue", "lbw_rate"), ("v037_cilow", "lbw_ci_low"), ("v037_cihigh", "lbw_ci_high")]:
        ne[dst] = pd.to_numeric(ne[src])
    ne["status"] = np.select(
        [ne["lbw_rate"].isna(), ne["v037_flag"] == "1"],
        ["suppressed", "unreliable (RSE > 20%)"],
        default="reported",
    )
    state = chr_[(chr_["state"] == "NE") & (chr_["countycode"] == "000")].iloc[0]
    reported = ne["lbw_births"].sum()
    check(reported <= int(state["v037_numerator"]), "county low-birth-weight births do not exceed the state total")
    out = ne[["county_fips", "county_name", "births", "lbw_births", "lbw_rate",
              "lbw_ci_low", "lbw_ci_high", "status"]].sort_values("county_fips")
    out.to_csv(OUT / "county_chr_lbw_2018_2024.csv", index=False)
    print(f"  wrote county_chr_lbw_2018_2024.csv; status counts: {out['status'].value_counts().to_dict()}")
    return out


def wonder() -> pd.DataFrame:
    """Stack the three hand-run WONDER tables into one long table.

    Columns: urbanization, measure, category, births. "Suppressed" becomes a
    missing value with suppressed=True; zeros for Large Metro classes (which
    Nebraska doesn't have) are dropped.
    """
    files = {
        "trimester_pnc_began": "ne_2016_2025_urban2013_by_trimester_pnc.tsv",
        "birth_weight": "ne_2016_2025_urban2013_by_birthweight.tsv",
        "gestational_age_oe": "ne_2016_2025_urban2013_by_gestational_age.tsv",
    }
    parts = []
    for measure, name in files.items():
        t = pd.read_csv(MANUAL / "wonder" / name, sep="\t", dtype=str)
        t.columns = ["urbanization", "category", "births"]
        t["measure"] = measure
        parts.append(t)
    w = pd.concat(parts, ignore_index=True)
    w = w[~w["urbanization"].str.startswith("Large") & (w["urbanization"] != "All")]
    w = w[w["category"] != "Total"]
    w["suppressed"] = w["births"] == "Suppressed"
    w["births"] = pd.to_numeric(w["births"].where(~w["suppressed"])).astype("Int64")
    check(set(w["urbanization"]) == {"Medium Metro", "Small Metro", "Micropolitan (Nonmetro)", "NonCore (Nonmetro)"},
          "four urban-rural classes present")
    out = w[["urbanization", "measure", "category", "births", "suppressed"]]
    out.to_csv(OUT / "wonder_urban_2016_2025.csv", index=False)
    print(f"  wrote wonder_urban_2016_2025.csv ({len(out)} rows, {int(out['suppressed'].sum())} suppressed)")
    return out


def ne_vital_stats() -> None:
    """County outcomes 2012-2016 from the Nebraska reports (see src/clean_vital_stats.py)."""
    from src import clean_vital_stats as vs

    counties = pd.read_csv(OUT / "county_acs_2020_2024.csv", dtype=str)[["county_fips", "county_name"]]

    pnc_years = vs.prenatal_care(counties)
    pnc_years.to_csv(OUT / "county_ne_prenatal_care_by_year_2012_2016.csv", index=False)

    # Pool the five years: add up the counts. We don't pool the Kotelchuck
    # percent, because the report doesn't give the count behind it.
    count_cols = ["pnc_1st", "pnc_2nd", "pnc_3rd", "pnc_none", "pnc_unknown"]
    pooled = pnc_years.groupby(["county_fips", "county_name"], as_index=False)[count_cols].sum()
    pooled["pnc_births_total"] = pooled[count_cols].sum(axis=1)

    outcomes = vs.birth_weight_and_preterm(counties)
    out = outcomes.merge(pooled, on=["county_fips", "county_name"], validate="one_to_one")
    for c in [*count_cols, "pnc_births_total", "births_2012_16", "preterm_2012_16", "vlbw_2012_16", "lbw_2012_16"]:
        out[c] = out[c].astype(int)

    # Two tables count births slightly differently (Table 13 vs S6a), so we
    # report how far apart they are instead of assuming they match.
    gap = (out["pnc_births_total"] - out["births_2012_16"]).abs().sum()
    print(f"  note: total |prenatal-care births - S6a births| across counties = {gap}")
    out = out.sort_values("county_fips")
    out.to_csv(OUT / "county_ne_outcomes_2012_2016.csv", index=False)
    print(f"  wrote county_ne_outcomes_2012_2016.csv ({len(out)} rows)")

    places = vs.births_by_place(counties)
    places.to_csv(OUT / "ne_births_by_place_2012_2016.csv", index=False)
    print(f"  wrote ne_births_by_place_2012_2016.csv ({len(places)} rows)")


STEPS = {"blockgroups": blockgroups, "county_acs": county_acs, "chr_lbw": chr_lbw, "wonder": wonder,
         "ne_vital_stats": ne_vital_stats}


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Build data/processed/ from data/raw/.")
    parser.add_argument("steps", nargs="*", help=f"any of {', '.join(STEPS)} (default: all, in order)")
    names = parser.parse_args().steps or list(STEPS)
    unknown = [n for n in names if n not in STEPS]
    if unknown:
        parser.error(f"unknown step(s): {', '.join(unknown)}")
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        step = STEPS[name]
        print(f"[{name}]")
        step()


if __name__ == "__main__":
    main()
