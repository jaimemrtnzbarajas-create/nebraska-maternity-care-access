# CDC WONDER exports (urban–rural cross-check)

CDC WONDER does not let scripts query state, county or urbanization data
through its API ("only national data are available for query by the API",
https://wonder.cdc.gov/wonder/help/wonder-api.html). These three tables were
therefore run by hand in the web form on 2026-12-19 and copied here
unchanged. Thousands separators were removed, and "Suppressed" is kept as
published. They are tracked in git because `make download` cannot re-create
them.

| File | Grouped by | Saved query (re-opens the same result) |
|---|---|---|
| `ne_2016_2025_urban2013_by_trimester_pnc.tsv` | 2013 Urbanization × Trimester Prenatal Care Began | https://wonder.cdc.gov/controller/saved/D149/D535F272 |
| `ne_2016_2025_urban2013_by_birthweight.tsv` | 2013 Urbanization × Infant Birth Weight 12 | https://wonder.cdc.gov/controller/saved/D149/D535F273 |
| `ne_2016_2025_urban2013_by_gestational_age.tsv` | 2013 Urbanization × OE Gestational Age Recode 10 | https://wonder.cdc.gov/controller/saved/D149/D535F274 |

**Settings for all three:** database *Natality, 2016–2025 expanded* (D149);
state of residence = Nebraska (31); all years 2016–2025; urbanization scheme =
NCHS 2013; gestational age = obstetric estimate; show zero values and
suppressed cells. Nebraska has no Large Central or Large Fringe Metro
counties, so those rows are all 0 and are left out of the gestational-age
file.

**Copying check:** for every urban–rural group with no suppressed cell, the
rows in each file add up exactly to that group's total births in the
prenatal-care file. We did *not* use totals to work out any suppressed cell.

**Terms (NCHS data use restrictions):** statistical use only; **never present
or publish any statistic based on 9 or fewer births** (including rates);
make no attempt to identify anyone. Accepting these terms is part of running
the query.

**Citation (as WONDER gives it):** Centers for Disease Control and Prevention,
National Center for Health Statistics. National Vital Statistics System,
Natality on CDC WONDER Online Database. Data are from the Natality Records
2016-2025, as compiled from data provided by the 57 vital statistics
jurisdictions through the Vital Statistics Cooperative Program. Accessed at
http://wonder.cdc.gov/natality-expanded-current.html on Dec 19, 2026.

**To redo by hand:** open https://wonder.cdc.gov/natality-expanded-current.html,
click *I Agree*. In section 1, group by *2013 Urbanization* and then the
outcome variable. In section 2, choose *States → Nebraska*. Leave *Year* as
*All Years*. Tick *Show Zero Values* and *Show Suppressed* under Other
Options, then click *Send*.
