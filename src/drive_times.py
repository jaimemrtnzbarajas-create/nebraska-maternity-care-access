"""Drive time from every Nebraska block group to its nearest delivering hospital.

Run with:  uv run python -m src.drive_times      (after src.roads and src.hospital_lists)

In plain terms:
- Start: the population-weighted center of each 2020 Census block group.
- End: each hospital in hospital_lists.csv that is within 250 km (155 miles) in
  a straight line. The nearest one by road is always well inside that.
- Valhalla finds the fastest route by car, with no traffic. We keep the
  smallest time among the hospitals that delivered in each period.

Outputs:
- drive_time_matrix.csv: one row per block group and hospital pair
- drive_times_blockgroup.csv: one row per block group; nearest hospital per period
- drive_times_county.csv: averages and shares per county, weighted by women 15-44
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from src.clean import check
from src.hospital_lists import PERIODS, YEARS
from src.hospitals import OUT
from src.roads import CONFIG

MAX_KM = 250
BATCH = 25  # block groups per request
# Memory. Each worker is a separate program with its own copy of the roads, about
# 1.5 GB each, so we use only two, whatever the computer.
WORKERS = 2
CACHE_BYTES = 256 * 1024 * 1024  # road data each worker may keep in memory
# Valhalla sets memory aside in advance for this many road points per search. Its
# default (2 million) adds up to over 6 GB per worker. Linux only counts what gets
# used, but Windows counts it all, and the script ran out. Searches that need more
# than this still get it, so results don't change.
RESERVED_POINTS = 100_000
KM_PER_MILE = 1.609344
# Start and end each trip on a public street: not a private lane or parking lot
# (gated ones have no legal way out, so no route is found), and not a freeway.
PUBLIC_STREETS = {"min_road_class": "residential", "max_road_class": "trunk", "exclude_ramp": True}
BANDS = (30, 60)  # minutes; the cutoffs used in national studies of obstetric access


def straight_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(a))


_actor = None


def make_actor():
    import valhalla

    config = json.loads(CONFIG.read_text())
    config["mjolnir"]["max_cache_size"] = CACHE_BYTES
    config["thor"]["max_reserved_labels_count_bidir_dijkstras"] = RESERVED_POINTS
    # Without this, Valhalla prints a line per request, plus "errors" about
    # optional files (live traffic) that we don't use. Real failures still stop the script.
    config["logging"]["type"] = ""
    return valhalla.Actor(config)


def route_batch(job: tuple[list, list]) -> list[tuple]:
    """Ask Valhalla for all times between a few block groups and the hospitals near them."""
    global _actor
    if _actor is None:
        _actor = make_actor()
    starts, ends = job
    answer = _actor.matrix({
        "sources": [{"lon": x, "lat": y, "search_filter": PUBLIC_STREETS} for _, x, y in starts],
        "targets": [{"lon": x, "lat": y, "search_filter": PUBLIC_STREETS} for _, x, y in ends],
        "costing": "auto",
        "units": "miles",
    })
    return [(starts[c["from_index"]][0], ends[c["to_index"]][0], c["time"], c["distance"])
            for row in answer["sources_to_targets"] for c in row]


def matrix(bg: pd.DataFrame, h: pd.DataFrame) -> pd.DataFrame:
    jobs = []
    bg = bg.sort_values("geoid")  # neighbors sit next to each other, so batches are compact
    for i in range(0, len(bg), BATCH):
        b = bg.iloc[i:i + BATCH]
        far = straight_km(b.lat.values[:, None], b.lon.values[:, None], h.lat.values, h.lon.values).min(axis=0)
        jobs.append((list(b[["geoid", "lon", "lat"]].itertuples(index=False, name=None)),
                     list(h.loc[far <= MAX_KM, ["ccn", "lon", "lat"]].itertuples(index=False, name=None))))
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = [r for part in pool.map(route_batch, jobs) for r in part]
    m = pd.DataFrame(rows, columns=["geoid", "ccn", "seconds", "miles"])
    m["minutes"] = (m.pop("seconds") / 60).round(1)
    return m


def nearest(m: pd.DataFrame, ccns: set[str], name: str) -> pd.DataFrame:
    best = m[m["ccn"].isin(ccns)].sort_values(["minutes", "ccn"]).drop_duplicates("geoid").set_index("geoid")
    return best[["minutes", "miles", "ccn"]].add_suffix(f"_{name}")


def main() -> None:
    bg = pd.read_csv(OUT / "blockgroups_2020.csv", dtype={"geoid": str, "county_fips": str})
    h = pd.read_csv(OUT / "hospital_lists.csv", dtype={"ccn": str})
    ever = h[h.filter(regex="^(delivers|unsure)_").any(axis=1)]

    m = matrix(bg, ever)
    print(f"  {len(m):,} pairs; no route found for {m.minutes.isna().sum():,}")
    m = m.dropna(subset=["minutes"])
    m.to_csv(OUT / "drive_time_matrix.csv", index=False)

    sets = {p: set(h.loc[h[f"delivers_{p}"], "ccn"]) for p in PERIODS}
    un12, un18 = set(h.loc[h["unsure_2012_2016"], "ccn"]), set(h.loc[h["unsure_2018"], "ccn"])
    # The "other answer" for border hospitals whose status isn't confirmed.
    sets["2016_unsure_in"] = sets["2016"] | un12
    sets["2018_unsure_in"], sets["2018_unsure_out"] = sets["2018"] | un18, sets["2018"] - un18

    out = bg[["geoid", "county_fips", "women_15_44"]].set_index("geoid")
    for name, ccns in sets.items():
        out = out.join(nearest(m, ccns, name))
    # 2012-2016: the average of the five yearly drive times.
    out["minutes_2012_2016"] = out[[f"minutes_{y}" for y in YEARS]].mean(axis=1).round(1)
    check(out.filter(like="minutes_").notna().all().all(), "every block group has a drive time in every period")
    out.reset_index().to_csv(OUT / "drive_times_blockgroup.csv", index=False)

    names = pd.read_csv(OUT / "county_acs_2020_2024.csv", dtype={"county_fips": str}).set_index("county_fips")
    w = out["women_15_44"]
    county = pd.DataFrame({"women_15_44": w.groupby(out["county_fips"]).sum()})
    county.insert(0, "county_name", names["county_name"].reindex(county.index))
    print(f"\n  women 15-44: {w.sum():,}")
    for p in ("2012_2016", "2018", "2018_unsure_in", "2018_unsure_out", "2024", "today", "2016", "2016_unsure_in"):
        t = out[f"minutes_{p}"]
        county[f"mean_minutes_{p}"] = ((t * w).groupby(out["county_fips"]).sum() / county["women_15_44"]).round(1)
        line = f"  {p:16} mean {np.average(t, weights=w):5.1f} min"
        for b in BANDS:
            over = w.where(t > b, 0)
            county[f"pct_over_{b}_{p}"] = (100 * over.groupby(out["county_fips"]).sum() / county["women_15_44"]).round(1)
            line += f" | over {b} min: {over.sum():6,} ({over.sum() / w.sum():.1%})"
        print(line)
        # Sample drives on Google Maps ran about 4% longer, so show how much the counts depend on that.
        print(" " * 19 + "over 30 min if drives took 5% / 10% longer: "
              + " / ".join(f"{w[t * f > 30].sum():,}" for f in (1.05, 1.10)))
    check(county["women_15_44"].gt(0).all() and len(county) == 93, "all 93 counties have a result")
    county.reset_index().to_csv(OUT / "drive_times_county.csv", index=False)


if __name__ == "__main__":
    main()
