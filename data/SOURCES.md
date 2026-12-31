# Data sources

Every dataset used in this project gets an entry here **before** any code uses it.
Raw files are not stored in git; `make download` re-fetches them, and each folder in `data/raw/` keeps a `manifest.json` with the URL, retrieval time and SHA-256 of every file.

Template for each entry:

```
## <Short name>
- **Name:** full official title of the dataset or table
- **Publisher:** agency or organization
- **URL:** exact download page or API endpoint
- **Date downloaded:** YYYY-MM-DD
- **License / terms:** e.g. public domain (U.S. federal work), CC BY 4.0, data use agreement
- **Years / geography covered:**
- **Suppression rules:** what the publisher hides and why (e.g. counts under 10)
- **Notes:** anything a reader needs to interpret it
- **Used by:** which script reads it
```

Hand-built tables in `data/manual/` (for example the list of delivering hospitals)
also carry a `source_url` column on every row.

---

## NE Vital Statistics Reports 2012–2016
- **Name:** Nebraska Vital Statistics Report (annual), 2012, 2013, 2014, 2015, 2016
- **Publisher:** Nebraska Department of Health and Human Services (DHHS), Vital Statistics
- **URL:** https://dhhs.ne.gov/Vital%20Statistics%20Reports/Vital%20Statistics%20Report%202012.pdf (same pattern for 2013–2015); 2016 is https://dhhs.ne.gov/Vital%20Statistics%20Reports/Vital%20Stats%20Report%202016.pdf
- **Date downloaded:** 2026-12-19 (exact times and SHA-256 in `data/raw/ne_vital_stats/manifest.json`)
- **License / terms:** Public state government report. No license is stated; cited as the source and not redistributed (raw files are not in git).
- **Years / geography covered:** Births to Nebraska residents, by county of residence (all 93 counties).
- **Suppression rules:** The county tables in these reports show small counts, including 0–5. Teen births under 5 are withheld in Table 7. The report itself warns that "rates based on small numbers may not be reliable." We report pooled 2012–2016 values and group small counties (see README).
- **Notes:** DHHS states the complete annual report "is not available after 2016." Tables used: 13 (trimester prenatal care began, % inadequate care, single year), 15 (low and very low birth weight, 2016 and 2012–2016), and S6a/S6b (preterm, 2016 and 2012–2016). Table 13 is single-year, so we pool it across the five reports. A second copy of each 2012–2015 report sits under `dhhs.ne.gov/Reports/`. We checked that the 2012 and 2015 Table 13 are identical in both copies.
- **Used by:** `src/download.py` (`ne_vital_stats`); table extraction comes in a later phase.

## County Health Rankings, low birth weight (2018–2024)
- **Name:** CHR&R Analytic Data, Supplemental Release (March 25, 2026), measure v037 Low Birth Weight, plus its codebook
- **Publisher:** University of Wisconsin Population Health Institute, County Health Rankings & Roadmaps
- **URL:** https://www.countyhealthrankings.org/sites/default/files/media/document/analytic_supplement_20260325%5B1%5D.csv (codebook: https://www.countyhealthrankings.org/sites/default/files/media/document/Analytic_Dataset_Codebook_Supplemental_Release_20260325%5B1%5D.pdf), listed at https://www.countyhealthrankings.org/health-data/methodology-and-sources/rankings-data-documentation
- **Date downloaded:** 2026-12-19 (see `data/raw/chr/manifest.json`)
- **License / terms:** Free for personal, educational and non-profit use; no commercial use without permission; must not suggest endorsement. Required citation: "University of Wisconsin Population Health Institute. County Health Rankings & Roadmaps. www.countyhealthrankings.org." (https://www.countyhealthrankings.org/terms-use)
- **Years / geography covered:** Births 2018–2024 pooled, every U.S. county (we keep Nebraska's 93).
- **Suppression rules:** Suppressed where a county has fewer than 10 low-birth-weight births in the seven years (`v037_flag` = 2). Flag 1 means relative standard error above 20%, so the estimate is unreliable. In Nebraska, 15 of 93 counties have no value (their flag column is blank in this file, not 2) and 23 more are flagged 1 (unreliable), so only 55 have a stable county estimate. This is one reason we will group counties.
- **Notes:** Built from the full NCHS natality files, which name every county, unlike public CDC WONDER. Has numerator, denominator and confidence interval.
- **Used by:** `src/download.py` (`chr_lbw`)

## Census 2020 block group centers of population
- **Name:** 2020 Centers of Population by Block Group, Nebraska (`CenPop2020_Mean_BG31.txt`)
- **Publisher:** U.S. Census Bureau
- **URL:** https://www2.census.gov/geo/docs/reference/cenpop2020/blkgrp/CenPop2020_Mean_BG31.txt
- **Date downloaded:** 2026-12-19 (see `data/raw/census_centers/manifest.json`)
- **License / terms:** U.S. federal government work; public domain.
- **Years / geography covered:** 2020 Census; every Nebraska block group, with total population and the latitude/longitude of its population-weighted center.
- **Suppression rules:** None (no counts by age or sex).
- **Notes:** We use these points, not the geometric middle of each block group, as the trip origins for drive time.
- **Used by:** `src/download.py` (`census_centers`)

## Census 2020 DHC, women 15–44 by block group
- **Name:** 2020 Census Demographic and Housing Characteristics File (DHC), table P12 "Sex by Age for Selected Age Categories"; variables P12_001N (total) and P12_030N–P12_038N (females 15–17 through 40–44)
- **Publisher:** U.S. Census Bureau
- **URL:** https://api.census.gov/data/2020/dec/dhc?get=NAME,P12_001N,P12_030N,...,P12_038N&for=block+group:*&in=state:31+county:*+tract:* (the exact URL, without the key, is in `data/raw/census_dhc/manifest.json`)
- **Date downloaded:** 2026-12-19
- **License / terms:** U.S. federal government work; public domain. The API needs a free key (https://api.census.gov/data/key_signup.html) and its terms of service apply.
- **Years / geography covered:** April 1, 2020; all 1,648 Nebraska block groups. Total population 1,961,504; women 15–44 = 381,068.
- **Suppression rules:** None. The 2020 Census instead adds statistical noise ("differential privacy"), so very small block-group counts are less exact. Totals at county level and above are reliable.
- **Notes:** These are actual census counts, not survey estimates.
- **Used by:** `src/download.py` (`census_dhc`)

## ACS 5-year 2020–2024, women 15–44 by county
- **Name:** American Community Survey 5-year estimates, 2020–2024, table B01001 "Sex by Age": B01001_001E (total) and B01001_030E–B01001_038E (females 15–44), with margins of error (…M)
- **Publisher:** U.S. Census Bureau
- **URL:** https://api.census.gov/data/2024/acs/acs5 (exact query, without the key, in `data/raw/census_acs/manifest.json`)
- **Date downloaded:** 2026-12-19
- **License / terms:** U.S. federal government work; public domain; Census API terms.
- **Years / geography covered:** 2020–2024 pooled survey; all 93 Nebraska counties.
- **Suppression rules:** None at county level for this table. Small counties have large margins of error, which we will report.
- **Notes:** Used only to check whether the picture changed after 2020.
- **Used by:** `src/download.py` (`census_acs`)

## CDC WONDER Natality, expanded (2016–2025), Nebraska by urban–rural class
- **Name:** Natality, 2016–2025 expanded (database D149): births to Nebraska residents by NCHS 2013 urbanization × (trimester prenatal care began | birth weight | gestational age)
- **Publisher:** CDC, National Center for Health Statistics
- **URL:** https://wonder.cdc.gov/natality-expanded-current.html; saved queries D535F272, D535F273, D535F274 (links in `data/manual/wonder/README.md`)
- **Date downloaded:** 2026-12-19 (run by hand in the web form; scripts can't query state-level data)
- **License / terms:** NCHS data use restrictions: statistical use only; **no statistic based on 9 or fewer births may be shown**; no attempt to identify anyone.
- **Years / geography covered:** 2016–2025 pooled; Nebraska residents in 4 urban–rural classes (Medium Metro, Small Metro, Micropolitan, NonCore). Nebraska has no Large Metro counties.
- **Suppression rules:** WONDER hides cells of 1–9 births ("Suppressed") and then hides totals that would reveal them.
- **Notes:** Tables are stored as exported in `data/manual/wonder/`. Each row was checked against the group totals.
- **Used by:** later analysis (urban–rural check)

## CMS Provider of Services (POS) files, hospitals
- **Name:** Provider of Services File – Hospital & Non-Hospital Facilities, December of 2012, 2016 and 2018, and Q3 2026
- **Publisher:** Centers for Medicare & Medicaid Services (CMS)
- **URL:** https://data.cms.gov/sites/default/files/2021-01/POS_OTHER_DEC12_0.csv, https://data.cms.gov/sites/default/files/2021-01/POS_OTHER_DEC16.csv, https://data.cms.gov/sites/default/files/2019-12/POS_OTHER_DEC18.csv, https://data.cms.gov/sites/default/files/2026-10/e5a8afbb-a1f4-4d3b-bdb9-3968e194da0e/Hospital_and_other.DATA.Q3_2026.csv (found through https://data.cms.gov/data.json; landing page https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/provider-of-services-file-hospital-non-hospital-facilities)
- **Date downloaded:** 2026-12-19; December 2018 file 2026-12-31 (`data/raw/cms_pos/manifest.json`)
- **License / terms:** U.S. federal government work, public domain.
- **Years / geography covered:** Every Medicare-certified provider in the U.S. at each date. We keep active short-term and Critical Access Hospitals in Nebraska and in the 40 out-of-state counties that touch Nebraska.
- **Suppression rules:** None (facility records, not people).
- **Notes:** `OB_SRVC_CD` is the obstetric-services code: 0 = none, 1 = by hospital staff, 2 = under arrangement, 3 = both. Hospitals fill it in themselves at certification, and it isn't always kept up to date, so we check it against births (Phase 4 decision note). The 2026 file gives the candidates for the current-hospital list (Phase 4b).
- **Used by:** `src/download.py` (`cms_pos`), `src/hospitals.py`, `src/hospitals_current.py`, `src/hospital_lists.py`

## Census county adjacency file (2023)
- **Name:** County Adjacency File, 2023
- **Publisher:** U.S. Census Bureau
- **URL:** https://www2.census.gov/geo/docs/reference/county_adjacency/county_adjacency2023.txt
- **Date downloaded:** 2026-12-19 (`data/raw/census_adjacency/manifest.json`)
- **License / terms:** U.S. federal government work, public domain.
- **Years / geography covered:** Every U.S. county and the counties it touches.
- **Suppression rules:** None.
- **Notes:** Defines the "border ring": out-of-state counties that touch Nebraska, where hospitals Nebraskans may drive to are kept.
- **Used by:** `src/hospitals.py`

## Census Geocoder (batch address matching)
- **Name:** Census Geocoder, `locations/addressbatch`, benchmark Public_AR_Current
- **Publisher:** U.S. Census Bureau
- **URL:** https://geocoding.geo.census.gov/geocoder/locations/addressbatch (documentation: https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html)
- **Date downloaded:** 2026-12-19 (request and answer saved in `data/raw/census_geocoder/`)
- **License / terms:** Free public U.S. government service; results are public domain.
- **Years / geography covered:** Hospital street addresses from the CMS POS files.
- **Suppression rules:** None.
- **Notes:** Only single, unambiguous matches are used. P.O. boxes and suite numbers are removed before matching.
- **Used by:** `src/geocode.py`

## Census TIGER/Line 2024 landmarks
- **Name:** TIGER/Line Shapefiles 2024, Point Landmarks (POINTLM) and Area Landmarks (AREALM), for NE, CO, IA, KS, MO, SD, WY
- **Publisher:** U.S. Census Bureau
- **URL:** https://www2.census.gov/geo/tiger/TIGER2024/POINTLM/ and https://www2.census.gov/geo/tiger/TIGER2024/AREALM/ (files `tl_2024_<state FIPS>_pointlm.zip`, `tl_2024_<state FIPS>_arealm.zip`)
- **Date downloaded:** 2026-12-19 (`data/raw/tiger_landmarks/manifest.json`)
- **License / terms:** U.S. federal government work, public domain.
- **Years / geography covered:** 2024 landmarks; we use only hospitals (feature code K1231).
- **Suppression rules:** None.
- **Notes:** Used only for hospitals the geocoder couldn't match, and only when the landmark's name clearly identifies the hospital (see `data/manual/hospital_location_fixes.csv`).
- **Used by:** `src/geocode.py`

## Census 2024 Gazetteer, places
- **Name:** 2024 Gazetteer Files, Places (national)
- **Publisher:** U.S. Census Bureau
- **URL:** https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2024_Gazetteer/2024_Gaz_place_national.zip
- **Date downloaded:** 2026-12-19 (`data/raw/census_gazetteer/manifest.json`)
- **License / terms:** U.S. federal government work, public domain.
- **Years / geography covered:** Every incorporated place and CDP, 2024, with an internal point.
- **Suppression rules:** None.
- **Notes:** Last-resort hospital location (town center), always flagged "approximate".
- **Used by:** `src/geocode.py`

## CMS Maternal Health – Hospital (2025)
- **Name:** Maternal Health – Hospital (Care Compare), plus CMS's Footnote Crosswalk
- **Publisher:** Centers for Medicare & Medicaid Services (CMS)
- **URL:** https://data.cms.gov/provider-data/dataset/nrdb-3fcy
- **Date downloaded:** 2026-12-24 (`data/raw/cms_maternal/manifest.json`)
- **License / terms:** U.S. federal government work, public domain.
- **Years / geography covered:** Hospitals that report to CMS, calendar year 2025.
- **Suppression rules:** Footnote 1 marks hospitals with too few cases to report. We record "some deliveries, too few to publish" and never estimate the number.
- **Notes:** The sample size of measure PC_07a (severe obstetric complications) is used as the count of deliveries. In measure SM_7 a hospital can state that it has no labor and delivery care. Small hospitals often report nothing, so missing data is not evidence of no births.
- **Used by:** `src/hospitals_current.py`

## OpenStreetMap roads (Geofabrik extracts)
- **Name:** OpenStreetMap data extracts for NE, CO, IA, KS, MO, SD and WY, as of January 1, 2026
- **Publisher:** OpenStreetMap contributors, packaged by Geofabrik GmbH
- **URL:** https://download.geofabrik.de/north-america/us.html (exact file URLs in `data/raw/osm/manifest.json`)
- **Date downloaded:** see `data/raw/osm/manifest.json`
- **License / terms:** Open Database License (ODbL) 1.0. Credit "© OpenStreetMap contributors" wherever results appear.
- **Years / geography covered:** Roads as mapped on January 1, 2026, for Nebraska and every state it borders.
- **Suppression rules:** None.
- **Notes:** About 1 GB in total. One pinned date, so every run uses the same roads. Drive times for earlier years use these roads too.
- **Used by:** `src/roads.py`

## Nebraska Birthing Facilities 2018
- **Name:** Nebraska Birthing Facilities 2018 (Revised August 2018)
- **Publisher:** Nebraska DHHS, Early Hearing Detection and Intervention program
- **URL:** https://dhhs.ne.gov/EHDIEarly%20Hearing%20Detection%20and%20Intervention/NEBRASKA%20BIRTH%20FACILITIES%20SCREENING%20TYPE%2008-2018.pdf
- **Date downloaded:** 2026-12-31 (`data/raw/ne_birth_facilities/manifest.json`)
- **License / terms:** Public state document; no license stated.
- **Years / geography covered:** 54 facilities in Nebraska, August 2018.
- **Suppression rules:** None (no counts).
- **Notes:** Entered by hand in `data/manual/ne_birth_facilities_2018.csv` with each facility's CMS number. Includes two hospitals with almost no recorded births.
- **Used by:** `src/hospital_lists.py`

## Sample drives on Google Maps (hand-built)
- **Name:** `data/manual/drive_time_checks.csv`
- **Publisher:** This project; times read by hand from Google Maps
- **URL:** The directions link on every row (`source_url`)
- **Date downloaded:** 2026-12-31, about 1 PM Central
- **License / terms:** Google Maps terms. Eight times noted for comparison only; no Google data is used in the results.
- **Years / geography covered:** Eight drives across Nebraska.
- **Suppression rules:** None.
- **Notes:** `valhalla_minutes` and `osrm_minutes` are the two routers' times for the same trips.
- **Used by:** Phase 5 decision note

## Current hospital evidence (hand-built)
- **Name:** `data/manual/hospitals_current_evidence.csv`
- **Publisher:** This project, from hospital websites, news, public directories, CMS files and phone calls to hospitals
- **URL:** One or more in `source_url` on every row. The most used is NPQIC's list of Nebraska birthing hospitals: https://npqic.org/about/our-partners.html (undated)
- **Date downloaded:** 2026-12-24 to 2026-12-31 (`date_checked` on every row)
- **License / terms:** Facts recorded in our own words; pages are linked, not copied.
- **Years / geography covered:** 132 hospitals in Nebraska and bordering counties, December 2026.
- **Suppression rules:** No count of 9 or fewer births is recorded.
- **Notes:** Method and limits in `docs/decisions/phase4b-hospitals-current.md`.
- **Used by:** `src/hospitals_current.py`

---

# Planned sources

None right now. A source needed by a later phase is listed here until it is downloaded.
