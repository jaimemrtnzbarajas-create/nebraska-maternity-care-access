"""One table that says, for each hospital, in which years it delivered babies.

Run with:  uv run python -m src.hospital_lists

Drive times are computed against several dated lists (chosen in Phase 5; see
docs/decisions/phase5-drive-times.md):

- 2012 to 2016, one list per year: from hospitals_2012_2016.csv.
- 2018: Nebraska's own list of birthing facilities (August 2018), minus two
  towns where the state recorded almost no births in 2014-2016. Across the
  border: hospitals flagged for obstetrics in CMS's December 2018 file.
- 2024 (end of year): hospitals delivering today, plus those whose units are
  known to have closed after November 2024.
- today: hospitals_current.csv.

Where a border hospital's status in a period can't be confirmed, the main
answer goes in the `delivers_` column and the hospital is marked in `unsure_`,
so the drive-time step can test the other answer too.
"""

from __future__ import annotations

import pandas as pd

from src.clean import check
from src.hospitals import MANUAL, MIN_BIRTHS, OB_YES, OUT, YEARS, pos, ring_counties

PERIODS = [*map(str, YEARS), "2018", "2024", "today"]
NORTON, PINE_RIDGE_NOW = "171348", "430098"  # see build()
# MercyOne Siouxland, Sioux City: stopped obstetrics September 1, 2020.
# https://www.kwit.org/local-news/2020-07-16/mercyone-to-stop-providing-obstetrics-services-sept-1
MERCYONE_SIOUX_CITY = "160153"


def build() -> pd.DataFrame:
    old = pd.read_csv(OUT / "hospitals_2012_2016.csv", dtype=str).fillna("").set_index("ccn")
    now = pd.read_csv(OUT / "hospitals_current.csv", dtype=str).fillna("").set_index("ccn")
    state18 = pd.read_csv(MANUAL / "ne_birth_facilities_2018.csv", dtype=str).set_index("ccn")

    h = pd.concat([now, old[~old.index.isin(now.index)]])[["name", "city", "state", "lon", "lat", "geocode_method"]]
    ne = h["state"].eq("NE")
    old, now_ = old.reindex(h.index).fillna(""), now.reindex(h.index).fillna("")

    for y in YEARS:
        h[f"delivers_{y}"] = old["years_delivering"].str.contains(str(y))
    h["unsure_2012_2016"] = old["status_2012_2016"].str.startswith("uncertain")

    # 2018, Nebraska. The state's list is about newborn hearing screening, and it
    # includes Schuyler and Tecumseh, where almost no births were recorded.
    births = pd.to_numeric(old["births_at_location_2016"], errors="coerce")
    ne18 = ne & h.index.isin(state18.index) & ~(births < MIN_BIRTHS)
    # 2018, border. Norton's own history says it restarted deliveries around 2020.
    cms18 = pos("2018Q4", ring_counties()).set_index("PRVDR_NUM")["OB_SRVC_CD"].reindex(h.index)
    flagged18 = ~ne & cms18.isin(OB_YES) & (h.index != NORTON)
    h["delivers_2018"] = ne18 | flagged18
    # A CMS flag counts as confirmed if the hospital still delivers or has a known, later end date.
    known_later = now_["status_current"].eq("delivering") | (now_["ended"] >= "2018-12") | (h.index == MERCYONE_SIOUX_CITY)
    # Pine Ridge kept running but lost its Medicare number from 2017 on, so CMS's 2018 file can't say.
    h["unsure_2018"] = (flagged18 & ~known_later) | (h.index == PINE_RIDGE_NOW)

    h["delivers_today"] = now_["status_current"].eq("delivering")
    h["delivers_2024"] = h["delivers_today"] | (now_["ended"] >= "2024-12")

    check(set(state18.index) <= set(h.index), "every hospital on the state's 2018 list is in our tables")
    check(len(state18) == 54, "all 54 facilities on the state's 2018 list are entered")
    check(h[["lon", "lat"]].notna().all().all() and (h["lon"] != "").all(), "every hospital has a location")
    return h.reset_index().sort_values(["state", "city", "name"])


def main() -> None:
    h = build()
    h.to_csv(OUT / "hospital_lists.csv", index=False)
    print(f"  wrote hospital_lists.csv ({len(h)} hospitals)")
    counts = {p: h[h[f"delivers_{p}"]].groupby(h["state"].eq("NE").map({True: "Nebraska", False: "border"})).size()
              for p in PERIODS}
    print(pd.DataFrame(counts).to_string())
    for col in ("unsure_2012_2016", "unsure_2018"):
        print(f"  {col}:", ", ".join(h.loc[h[col], "city"] + " " + h.loc[h[col], "state"]))


if __name__ == "__main__":
    main()
