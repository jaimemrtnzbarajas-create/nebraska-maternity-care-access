# Processed data dictionary

`make clean_data` (or `uv run python -m src.clean`) builds these files in
`data/processed/` from `data/raw/` and `data/manual/`. They are not in git;
rebuild them any time. FIPS codes are text: state `31` + 3-digit county.

## `blockgroups_2020.csv`: where women of reproductive age live
One row per 2020 census block group (1,648).

| Column | Meaning |
|---|---|
| `geoid` | 12-digit block group ID (state + county + tract + block group) |
| `county_fips` | 5-digit county code |
| `total_pop` | Everyone, April 2020 |
| `women_15_44` | Females aged 15–44 (sum of nine DHC P12 age groups) |
| `lat`, `lon` | Population-weighted center of the block group: the drive-time starting point |

Checks: matches the official state total of 1,961,504. Every block group has a center point, and both files agree on its population.

## `county_acs_2020_2024.csv`: post-2020 population check
| Column | Meaning |
|---|---|
| `women_15_44_acs` | ACS 2020–2024 estimate of females 15–44 |
| `women_15_44_acs_moe90` | 90% margin of error, combined from the nine age groups as √(Σ MOE²), the Census Bureau's approximation |

## `county_ne_outcomes_2012_2016.csv`: main outcome table (Nebraska DHHS)
One row per county; all counts are births to county residents, **2012–2016 pooled**.

| Column | Source table | Meaning |
|---|---|---|
| `births_2012_16` | S6a | Live births |
| `preterm_2012_16` | S6a | Born before 37 weeks (gestational age by ultrasound) |
| `lbw_2012_16` | 15 | Under 2,500 g (low birth weight) |
| `vlbw_2012_16` | 15 | Under 1,500 g (very low birth weight; also counted in `lbw`) |
| `pnc_1st` … `pnc_none`, `pnc_unknown` | 13, summed over the 5 annual reports | Trimester prenatal care began |
| `pnc_births_total` | 13 | Sum of the five `pnc_` columns |

Checks: each table has 93 counties, and the county counts add up exactly to
the report's printed STATE/TOTAL row. `pnc_births_total` equals
`births_2012_16` in every county.

The Kotelchuck "% inadequate care" is kept only in the by-year file. It isn't
pooled, because the reports don't give the count behind the percent.

## `county_ne_prenatal_care_by_year_2012_2016.csv`
Table 13 for each year separately (465 rows = 93 counties × 5 years), including `pct_inadequate_kotelchuck`.

## `county_chr_lbw_2018_2024.csv`: recent low birth weight (County Health Rankings)
| Column | Meaning |
|---|---|
| `births`, `lbw_births` | Live births and low-birth-weight births, 2018–2024 pooled |
| `lbw_rate`, `lbw_ci_low`, `lbw_ci_high` | Share low birth weight, with CHR's 95% confidence interval |
| `status` | `reported`, `unreliable (RSE > 20%)`, or `suppressed` (no value published) |

## `wonder_urban_2016_2025.csv`: urban–rural check (CDC WONDER)
Long format: `urbanization` (NCHS 2013 class), `measure` (`trimester_pnc_began`,
`birth_weight`, `gestational_age_oe`), `category`, `births`, `suppressed`.
Suppressed cells are left blank, never filled in.

## `ne_births_by_place_2012_2016.csv`: births by place of occurrence (Nebraska DHHS)
Table 4 of the Vital Statistics Reports: births that *happened* in each place,
whoever the mother was. Used only to check which hospitals delivered.
| Column | Meaning |
|---|---|
| `year` | 2012–2016 |
| `county_fips`, `county_name` | County (blank on the `state` row) |
| `kind` | `state`, `county` (whole county), `town` (a town with its own row), or `balance` (the county outside those towns) |
| `place` | The name printed in the table |
| `births_occurring` | Births that happened there that year |

## `hospitals_2012_2016.csv`: hospitals and whether they delivered babies
One row per hospital (138): Nebraska, plus the out-of-state counties that touch
Nebraska. Method: `docs/decisions/phase4-hospitals.md`.
| Column | Meaning |
|---|---|
| `ccn` | CMS certification number (the hospital's ID) |
| `name`, `address`, `city`, `state`, `zip`, `county_fips` | From the 2016 CMS file (2012 if it closed before 2016) |
| `hospital_type` | `short-term acute` or `critical access` |
| `pos_ob_2012`, `pos_ob_2016` | CMS obstetric code: 0 none, 1 staff, 2 under arrangement, 3 both; `not in file` if not certified that year |
| `births_at_location_2012` … `_2016` | Nebraska only: births happening at the hospital's Table 4 place (town, county balance or county) |
| `status_2012_2016` | `delivering all 5 years`, `delivering some years`, `flagged by CMS but no births recorded`, `not delivering`; out of state: `delivering (CMS only)`, `uncertain (CMS flag changed 2012-2016)`, `not delivering` |
| `years_delivering` | The years it counts as delivering, `;`-separated |
| `evidence` | Plain-language reason for the status |
| `source_url` | The files the row rests on |
| `lon`, `lat` | Location (WGS84 degrees) |
| `geocode_method` | `census geocoder (street address)`, `census geocoder (corrected address…)`, `census TIGER/Line hospital landmark`, or `approximate: town center (Census Gazetteer)` |
| `geocode_detail` | The matched address, landmark or town |

## `hospitals_current.csv`: hospitals and whether they deliver babies today
One row per hospital (132), checked 2026-12-24. Method:
`docs/decisions/phase4b-hospitals-current.md`. ID, address and location columns
are the same as in `hospitals_2012_2016.csv`.
| Column | Meaning |
|---|---|
| `pos_ob_2026` | CMS obstetric code, Q3 2026: 0 none, 1 staff, 2 under arrangement, 3 both |
| `status_current` | `delivering`, `not delivering` or `uncertain` |
| `ended` | Month the unit stopped (YYYY-MM), only where a source gives it |
| `evidence`, `source_url`, `date_checked` | Why, where from, and when we looked |
| `cms_2025` | What the hospital's 2025 CMS data says: `deliveries reported`, `some deliveries, too few to publish` (can be emergency births only), `says it has no labor and delivery`, or `no delivery data` |
| `cms_deliveries_2025` | Deliveries counted by CMS in 2025, where published |

## `hospital_lists.csv`: which hospitals delivered in which period
One row per hospital in either list above (143). Method:
`docs/decisions/phase5-drive-times.md`.
| Column | Meaning |
|---|---|
| `ccn`, `name`, `city`, `state`, `lon`, `lat`, `geocode_method` | As above |
| `delivers_2012` … `delivers_2016`, `delivers_2018`, `delivers_2024`, `delivers_today` | True if it counts as delivering in that period (2018 = August for Nebraska, December for the border; 2024 = end of year) |
| `unsure_2012_2016`, `unsure_2018` | True for border hospitals whose status in that period isn't confirmed; tested both ways |

## `drive_time_matrix.csv`: every route calculated
One row per block group and hospital within 250 km: `geoid`, `ccn`, `miles`, `minutes`.

## `drive_times_blockgroup.csv`: nearest delivering hospital per block group
| Column | Meaning |
|---|---|
| `geoid`, `county_fips`, `women_15_44` | Block group, its county, and women 15–44 in 2020 |
| `minutes_<period>`, `miles_<period>`, `ccn_<period>` | Drive to the nearest delivering hospital, and which one |
| `minutes_2012_2016` | Average of the five yearly drive times |
| `…_unsure_in`, `…_unsure_out` | The same with unconfirmed border hospitals added or removed |

## `drive_times_county.csv`: county summary, weighted by women 15–44
| Column | Meaning |
|---|---|
| `mean_minutes_<period>` | Average drive time |
| `pct_over_30_<period>`, `pct_over_60_<period>` | Percent of women 15–44 more than 30 or 60 minutes away |

## Small numbers
Several of these tables contain counts of 9 or fewer. They're kept here so
they can be pooled, but **no figure, table or map in this project shows any
statistic based on 9 or fewer births.**
