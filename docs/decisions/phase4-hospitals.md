# Phase 4: Which hospitals delivered babies

Decided 2026-12-19. Code: `src/hospitals.py`, `src/geocode.py`.
Output: `data/processed/hospitals_2012_2016.csv` (described in `docs/data-dictionary.md`).

The study has two time windows (Phase 1 decision), so it needs two hospital
lists: one for 2012–2016 (Phase 4a, this note) and one for today (Phase 4b,
[`phase4b-hospitals-current.md`](phase4b-hospitals-current.md)). This note covers 4a.

## Options considered

| Option | What it is | Problem |
|---|---|---|
| A. CMS flag alone | Take every hospital whose CMS Provider of Services record says it offers obstetric services | Hospitals report the flag themselves and don't always update it after closing a unit |
| B. Hand-built list from hospital websites and news | Look up each hospital | Works for today, but hospital websites rarely say what they did 10 years ago |
| **C. CMS list, verified by births (chosen)** | CMS flag, checked against the state's count of births happening in the hospital's town each year | Needs town-level birth counts, which Nebraska publishes (Vital Statistics Report Table 4) |

Jaime chose C.

## Method

1. **Candidates.** Active short-term acute care and Critical Access Hospitals
   in the CMS POS files for December 2012 and December 2016, in Nebraska and
   in the **border ring**: the 40 out-of-state counties that touch Nebraska
   (Census county adjacency file). Nebraskans near the state line may deliver
   across it, so leaving those hospitals out would overstate drive times.
   Specialty hospitals (psychiatric, rehab, children's, long-term care) are
   left out. 138 hospitals in all.
2. **Births at the hospital's location.** Table 4 of the Nebraska Vital
   Statistics Report counts births by place of *occurrence* (where the baby
   was born, not where the mother lives), for towns of about 2,500+ people,
   the "balance" of each county, and each county. We read it from the 2014
   report (2012–2013) and the 2016 report (2014–2016), and check that towns
   add up to their county and counties to the state each year. Each Nebraska
   hospital is matched to its town row, else its county's balance row, else
   its county row (for counties with no large town).
3. **Rule.** A Nebraska hospital counts as delivering in a year if CMS flags
   obstetric services (code 1 or 3) in 2012 or 2016 **and** at least
   **10 births** happened at its location that year. Ten is the project-wide
   small-numbers line, and a working labor and delivery unit has many more:
   a handful of births in a town can be home births or emergencies.
4. **Out-of-state hospitals** have no Nebraska birth counts, so they rest on
   the CMS flag: "delivering (CMS only)" if flagged in both 2012 and 2016,
   "uncertain" if flagged in only one.
5. **Locations.** Street addresses are geocoded with the Census Geocoder.
   The 22 it couldn't match unambiguously are placed from
   `data/manual/hospital_location_fixes.csv`: a corrected address (1), a
   Census TIGER/Line hospital landmark whose name clearly identifies the
   hospital (8), or the town's Census internal point (13, flagged
   "approximate"). Every row there has a `source_url` and a note.

## Results

| | Hospitals |
|---|---|
| Nebraska: delivering all 5 years | 53 |
| Nebraska: delivering some years | 2 |
| Nebraska: flagged by CMS but no births recorded | 2 |
| Nebraska: not delivering | 33 |
| Border ring: delivering (CMS only) | 27 (CO 5, IA 5, KS 10, SD 5, WY 2) |
| Border ring: uncertain | 4 (CO 2, SD 2) |
| Border ring: not delivering | 17 |

Where the two sources disagree, the births decide:

- **CHI Health Midlands (Papillion)**: CMS flags it in both years, but
  births in Papillion dropped from hundreds to fewer than 10 a year after
  2013, so it counts as delivering in 2012–2013 only.
- **Johnson County Hospital (Tecumseh)**: delivering 2012–2013 only, for
  the same reason.
- **Dundy County Hospital (Benkelman)** and **Valley County Health System
  (Ord)**: flagged by CMS in 2012, but their locations never reached 10
  births in a year, so they are not counted.

Of the 82 delivering hospitals, 4 have approximate (town center) locations:
Pender, Sidney, Marysville KS and Rosebud SD. All are small towns where the
town center is within a few kilometres of the hospital.

## Limitations

- **Shared locations.** Where more than one CMS-flagged hospital is in the
  same town (6 in Omaha, 2 in Lincoln), the
  births can't be split between them, so the CMS flag decides which of them
  deliver. This matters little for drive times, because the hospitals are a
  few minutes apart.
- **County-level matches.** Hospitals in towns too small for their own
  Table 4 row are checked against the county's births (or the county's
  births outside its large towns). Births there can include home births or
  births at a second hospital in the county. Where a non-flagged hospital
  shares a location with a flagged one (for example Winnebago and Pender in
  Thurston County, or Kearney Regional and CHI Good Samaritan in Kearney),
  the births are attributed to the flagged hospital, and the evidence column
  says so. Whether Kearney Regional delivers today is checked in Phase 4b.
- **Out-of-state hospitals** rest on the CMS flag only. The 4 "uncertain"
  ones (Haxtun and Holyoke CO, Gregory and Pine Ridge SD) need a decision at
  the drive-time phase: count them or not, or test both ways.
- **Years within the window.** Two Nebraska hospitals delivered for only part
  of 2012–2016. The drive-time phase will decide whether to use one map for
  the whole window or one per year.
- A labor and delivery unit is not the same as a full obstetric service:
  this list doesn't distinguish level of care (for example neonatal
  intensive care).
