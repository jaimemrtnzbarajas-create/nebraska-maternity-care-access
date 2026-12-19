# Phase 1: data source decisions

**Decided (2026-12-19):**

- **Outcomes:** two time windows. (a) 2012–2016 county tables from the
  Nebraska DHHS Vital Statistics Report (prenatal care, low birth weight,
  preterm birth), compared against drive time to hospitals that were
  delivering *in 2012–2016*. (b) County Health Rankings low birth weight
  2018–2024, compared against current hospitals. (c) CDC WONDER by NCHS
  urban–rural class as an independent check.
- **Population:** 2020 Decennial Census (DHC), women 15–44, block groups at
  population-weighted centroids. ACS 5-year at county level as a check.
- **Hospitals:** hand-built tables (current and 2012–2016), Nebraska plus
  border states, one `source_url` per row. CMS Maternal Health data is only a
  cross-check.
- **Routing:** to be decided later. Leaning toward local OSRM.

The options considered and the reasons for each choice follow.

Nothing has been downloaded. This lists the candidate sources for each piece
of the question, their tradeoffs, and a recommendation. Once you choose, each
one gets an entry in `data/SOURCES.md` before any code touches it. This file
can go in the repo as `docs/decisions/phase1-data-sources.md`, so a reader can
see why each source was picked.

The question needs four pieces:
**A** where delivery care is, **B** where women of reproductive age live,
**C** prenatal care and birth outcomes, and **D** a way to compute drive time.

---

## A. Hospitals that deliver babies (a hand-built table)

No free public list reliably says "this hospital delivers babies," so this
table gets built by hand. Each row gets a `source_url` and a `date_checked`.

| Option | Pros | Cons |
|---|---|---|
| **A1. Nebraska DHHS licensed-hospital roster, with each hospital's labor and delivery status checked on its own website or in news reports** | Covers every hospital, including small Critical Access Hospitals. Each row has its own evidence. | Manual work on about 90 hospitals. A hospital website can be out of date. |
| A2. CMS *Maternal Health – Hospital* dataset ([data.gov](https://catalog.data.gov/dataset/maternal-health-hospital)) | Free, downloadable, official. | Based on payment-program reporting, which Critical Access Hospitals mostly don't do. Many rural Nebraska delivering hospitals are CAHs, so it misses exactly the places we care about. |
| A3. American Hospital Association survey, as used by the [UMN Rural Health Research Center](https://rhrc.umn.edu/wp-content/uploads/2025/11/Methodology-brief_v2_11.06.25.pdf) | The most rigorous approach researchers use. | The AHA survey is paid, and UMN doesn't publish its hospital-level list. |

**Recommendation:** A1, with A2 as a cross-check. Any disagreement between
the two gets a closer look.

**Also needed:** hospitals just across the state line (Iowa, South Dakota,
Kansas, Colorado, Wyoming, Missouri). A Nebraskan near a border may drive to
one of them. The list needs an "as of" date because units keep closing. For
example, CHI Health ended labor and delivery in Council Bluffs in July 2026
([WOWT](https://www.wowt.com/2026/07/10/chi-health-ending-labor-delivery-care-council-bluffs-hospital/)).

---

## B. Where women of reproductive age (15–44) live

| Option | Pros | Cons |
|---|---|---|
| **B1. 2020 Decennial Census (DHC file), females by age, at block group, using Census population-weighted centroids** | Actual counts, not survey estimates, so no margins of error. About 1,700 block groups in Nebraska, which is fine-grained enough for drive time. | A 2020 snapshot. |
| B2. American Community Survey 5-year (latest), table B01001, by tract or block group | More recent. | Survey estimates. In rural block groups, the margins of error on women 15–44 can be as large as the estimate. |

**Recommendation:** B1 for the main map, with B2 at county level as a check on
whether the picture changed after 2020. Both come through the Census API,
which is free (`CENSUS_API_KEY`).

"Population-weighted centroid" means the point where people actually live in
a block group, not its geographic middle. That matters in big rural block
groups where everyone lives near one town.

---

## C. Prenatal care and birth outcomes (the hard constraint)

Outcomes come from birth certificates, and small-number rules limit how
finely they can be broken down:

| Option | Geography | Pros | Cons |
|---|---|---|---|
| **C1. Nebraska DHHS annual Vital Statistics Report tables** | **County**, including pooled 5-year tables | Has the variables we need: trimester prenatal care began, adequacy (Kotelchuck), low birth weight, and preterm, all by county of residence (seen in the [2016 report](https://dhhs.ne.gov/Vital%20Statistics%20Reports/Vital%20Stats%20Report%202016.pdf), Tables 13, 15, S6). | **I still need to confirm the latest year these reports were published.** DHHS may have replaced them with dashboards. The tables are PDFs, so they need careful extraction. Small-county rates are unstable. |
| C2. [CDC WONDER Natality, expanded 2016–2024](https://wonder.cdc.gov/wonder/help/natality-expanded.html) | Only Douglas, Lancaster and Sarpy as named counties. Every other county is lumped into "Unidentified Counties." Also available by NCHS urban–rural class (6 levels). | Rich variables (month prenatal care began, gestational age, birth weight), many years, and a documented query interface. Counts of 1–9 are suppressed. | Can't link outcomes to drive time county by county. Only a rurality comparison is possible. |
| C3. [Nebraska DHHS Birth Dashboard](https://dhhs.ne.gov/Pages/About-The-Data-VS.aspx) | 19 local health department regions, plus urban-large, urban-small and rural | Recent years. Kotelchuck adequacy index. | Too coarse (19 units). Counts of 1–5 are suppressed. May not be downloadable. |
| C4. NCHS restricted-use geocoded natality files | Individual births | The best design. | Needs a formal application that takes months. Out of scope. |

**Recommendation:** C1 as the main analysis, with counties pooled over
several years and grouped by rurality where counts are small. C2 is an
independent check by urban–rural class. Before downloading anything, I'll
confirm how recent C1's county tables are. If they stop too long ago, I'll
come back with a revised plan rather than paper over the gap.

The design this leads to is an **ecological** one: county-level averages, not
individual women. The README will say plainly that a county-level association
doesn't tell us what happens to any individual (the "ecological fallacy").

---

## D. Drive time (chosen in a later phase; listed for context)

| Option | Pros | Cons |
|---|---|---|
| **D1. OSRM run locally (Docker), with an OpenStreetMap extract of Nebraska and neighboring states from Geofabrik** | Free, no rate limits, fully reproducible with a pinned extract date. | Needs Docker Desktop on your PC. |
| D2. OpenRouteService API | Easiest to start. | Needs a free key, has daily and matrix limits, and results change as the road data changes. |
| D3. Google or other commercial routing | Includes traffic. | Paid. Terms limit storing and publishing results. |

**Leaning:** D1. Your call when we get there.

---

## Update after checking C1 (2026-12-19)

Nebraska DHHS says the complete annual Vital Statistics Report **is not
available after 2016** ([Vital Statistics page](https://dhhs.ne.gov/Pages/vital-Statistics.aspx)).
So the newest county tables for prenatal care, low birth weight and preterm
birth are the 2016 report's **2012–2016 pooled** tables. Matching those with a
2026 hospital list would compare outcomes against hospitals that didn't
exist, or had already closed, at the time.

One more recent county source turned up:

- **County Health Rankings, low birth weight, 2018–2024 pooled**
  ([CHR measure page](https://www.countyhealthrankings.org/health-data/population-health-and-well-being/quality-of-life/physical-health/low-birth-weight)).
  It comes from the full NCHS natality files, which name all counties, unlike
  the public WONDER files. Counties with fewer than 10 low-birth-weight births
  are suppressed. There is no prenatal-care measure.
  *(To verify: the exact download file and its terms.)*

Another path is a formal request for recent county tables through DHHS
[Research Requests](https://dhhs.ne.gov/Pages/Research-Requests.aspx). It's
slow and the outcome is uncertain. You would send it, not me.

### Revised options

1. **Two time windows (recommended).** (a) 2012–2016 county tables for
   prenatal care, low birth weight and preterm birth, compared against drive
   times to the hospitals that were delivering *in 2012–2016*. (b) 2018–2024
   CHR low birth weight compared against recent hospitals. (c) WONDER
   urban–rural as a check. Extra work: a second, historical hospital list,
   built from closure tracking and news, with a source URL per row.
2. **Recent data only.** CHR low birth weight by county, plus prenatal care
   only by urban–rural class from WONDER. Simpler, but county-level prenatal
   care drops out.
3. **2012–2016 only.** Time-matched county analysis. The 2026 access map stays
   purely descriptive.
