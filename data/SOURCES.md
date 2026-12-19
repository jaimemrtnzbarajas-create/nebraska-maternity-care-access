# Data sources

Every dataset used in this project gets an entry here **before** any code uses it.
No data has been downloaded yet (Phase 0 is setup only).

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

# Planned sources (not yet downloaded)

Each one moves to a full entry above, with its download date and terms, in the
phase that first downloads it. The reasons for each choice are in
[`docs/decisions/phase1-data-sources.md`](../docs/decisions/phase1-data-sources.md).

| Short name | Publisher | Use | Link |
|---|---|---|---|
| NE Vital Statistics Report 2016 (county tables, 2012–2016) | Nebraska DHHS | Prenatal care, low birth weight, preterm by county | https://dhhs.ne.gov/Vital%20Statistics%20Reports/Vital%20Stats%20Report%202016.pdf |
| County Health Rankings, low birth weight (2018–2024) | Univ. of Wisconsin Population Health Institute | Recent low birth weight by county | https://www.countyhealthrankings.org/health-data/population-health-and-well-being/quality-of-life/physical-health/low-birth-weight |
| CDC WONDER Natality, expanded (2016–2024) | CDC / NCHS | Urban–rural cross-check | https://wonder.cdc.gov/natality-expanded-current.html |
| 2020 Decennial Census DHC, sex by age, block group | U.S. Census Bureau | Women 15–44 | Census API (URL recorded at download) |
| 2020 block group centers of population | U.S. Census Bureau | Where people live within each block group | (URL recorded at download) |
| ACS 5-year, B01001, county | U.S. Census Bureau | Post-2020 population check | Census API (URL recorded at download) |
| CMS Maternal Health – Hospital | CMS | Cross-check of the hospital list | https://catalog.data.gov/dataset/maternal-health-hospital |
