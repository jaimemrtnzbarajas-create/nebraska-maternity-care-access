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

## Small numbers
Several of these tables contain counts of 9 or fewer. They're kept here so
they can be pooled, but **no figure, table or map in this project shows any
statistic based on 9 or fewer births.**
