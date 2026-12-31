"""Build the list of hospitals that deliver babies today.

Run with:  uv run python -m src.hospitals_current

Candidates are every active general and Critical Access Hospital in Nebraska
and in the out-of-state counties that touch it, from CMS's Provider of Services
file for Q3 2026. The decision about each one (delivering, not delivering or
uncertain) was made by hand from websites, news and phone calls, and is kept in
data/manual/hospitals_current_evidence.csv with a source and date on every row.

This script joins the two, then compares each decision with CMS's Maternal
Health data for 2025, and stops if they conflict without an explanation. The
method and its limits are in docs/decisions/phase4-hospitals.md.
"""

from __future__ import annotations

import pandas as pd

from src.clean import check
from src.geocode import geocode_hospitals
from src.hospitals import MANUAL, OUT, RAW, pos, ring_counties

NO_UNIT = "Not Applicable (our hospital does not provide inpatient labor/delivery care)"
STATUSES = {"delivering", "not delivering", "uncertain"}


def cms_2025() -> pd.DataFrame:
    """What each hospital's 2025 CMS maternal data says about deliveries, one row per hospital.

    PC_07a (severe obstetric complications) is counted over deliveries, so its
    "Sample" is the number of deliveries CMS counted. Footnote 1 means there
    were too few to publish, which can include emergency births. SM_7 lets a hospital say it has no
    labor and delivery unit.
    """
    m = pd.read_csv(RAW / "cms_maternal" / "Maternal_Health-Hospital.csv", dtype=str, encoding="utf-8-sig")
    pc = m[m["Measure ID"] == "PC_07a"].set_index("Facility ID")
    sm = m[m["Measure ID"] == "SM_7"].set_index("Facility ID")["Score"]
    out = pd.DataFrame({"cms_deliveries_2025": pd.to_numeric(pc["Sample"], errors="coerce").astype("Int64")})
    out["cms_2025"] = "no delivery data"
    out.loc[sm.reindex(out.index).eq(NO_UNIT), "cms_2025"] = "says it has no labor and delivery"
    out.loc[pc["Footnote"].eq("1"), "cms_2025"] = "some deliveries, too few to publish"
    out.loc[out["cms_deliveries_2025"].notna(), "cms_2025"] = "deliveries reported"
    return out


def build() -> pd.DataFrame:
    p = pos("2026Q3", ring_counties())
    h = pd.DataFrame({
        "ccn": p["PRVDR_NUM"],
        "name": p["FAC_NAME"].str.title(),
        "address": p["ST_ADR"].str.title(),
        "city": p["CITY_NAME"].str.title(),
        "state": p["STATE_CD"],
        "zip": p["ZIP_CD"].str[:5],
        "county_fips": p["county_fips"],
        "hospital_type": p["PRVDR_CTGRY_SBTYP_CD"].map({"01": "short-term acute", "11": "critical access"}),
        "pos_ob_2026": p["OB_SRVC_CD"],
    })
    ev = pd.read_csv(MANUAL / "hospitals_current_evidence.csv", dtype=str).fillna("")
    check(ev["ccn"].is_unique and set(ev["ccn"]) == set(h["ccn"]),
          f"every one of the {len(h)} candidate hospitals has exactly one evidence row")
    check(set(ev["status_current"]) <= STATUSES and ev[["evidence", "source_url", "date_checked"]].ne("").all(axis=None),
          "every evidence row has a valid status, a source and a date")
    h = h.merge(ev.drop(columns=["name", "city", "state"]), on="ccn", validate="one_to_one")
    h = h.merge(cms_2025(), left_on="ccn", right_index=True, how="left")
    h["cms_2025"] = h["cms_2025"].fillna("no delivery data")

    # Only a published count is strong enough to stop the script. "Too few to publish"
    # can be a few emergency births at a hospital with no unit (Neligh, for example).
    had = h["cms_2025"].eq("deliveries reported")
    ended_since = h["ended"] >= "2025-01"  # it could have delivered in 2025 before closing
    check(not (had & h["status_current"].eq("not delivering") & ~ended_since).any(),
          "no hospital marked 'not delivering' has a published 2025 delivery count, unless its unit closed in 2025 or later")
    check(not (h["cms_2025"].eq("says it has no labor and delivery") & h["status_current"].ne("not delivering")).any(),
          "no hospital that told CMS it has no unit is marked delivering or uncertain")
    return h.sort_values(["state", "city", "name"], ignore_index=True)


def main() -> None:
    out = geocode_hospitals(build(), "hospitals_current")
    out.to_csv(OUT / "hospitals_current.csv", index=False)
    print(f"  wrote hospitals_current.csv ({len(out)} hospitals)")
    print(out.groupby(["state", "status_current"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
