# Phase 4b: Which hospitals deliver babies today

Checked 2026-12-24, with Neligh, Osceola, Norton, Hamburg, Hanover and Washington KS updated on 2026-12-31 in review. Code: `src/hospitals_current.py`.
Hand-built evidence: `data/manual/hospitals_current_evidence.csv` (one row per
hospital, each with a `source_url` and `date_checked`).
Output: `data/processed/hospitals_current.csv`.

## Method

1. **Candidates.** Every active general and Critical Access Hospital in the CMS
   Provider of Services file for Q3 2026, in Nebraska and the out-of-state
   counties that touch it: 132 hospitals.
2. **Evidence.** The CMS flag alone is out of date for some hospitals (it still
   lists Bellevue and Papillion as delivering), so each hospital got a decision
   from other sources:
   - the hospital's own website, or news about births or a closure;
   - NPQIC's list, which describes itself as all Nebraska birthing hospitals;
   - CMS's Maternal Health data for calendar year 2025, where hospitals report
     deliveries or say they have no labor and delivery unit;
   - phone calls by the project author to seven hospitals (Tecumseh, Ord, Osceola, Hamburg IA,
     and Norton, Hanover and Washington KS).
3. **Statuses.** *Delivering*: at least one source shows births now or in 2025,
   and we found no later closure. *Not delivering*: a closure report, the
   hospital's own statement, or, where neither exists, absence from
   NPQIC's list (Nebraska) or a CMS code of no obstetrics (border counties).
   *Uncertain*: sources conflict or are too thin. We don't guess.
4. **Automatic cross-check.** The script stops if a hospital marked "not
   delivering" has a published 2025 delivery count in the CMS data, unless its unit closed in
   2025 or later, or if one marked delivering told CMS it has no unit.

## Results

| | Delivering | Not delivering | Uncertain |
|---|---|---|---|
| Nebraska | 43 | 43 | 0 |
| Border counties | 19 (CO 5, IA 2, KS 6, MO 1, SD 3, WY 2) | 27 | 0 |

Of the 62 delivering hospitals, 58 also show 2025 deliveries in the CMS data.
The other four are Valentine (local radio reported 95 births by August 2026),
Pine Ridge (Indian Health Service page), Osceola (phone call and its own services page) and
Washington KS (phone call, and a state program counted it as a birthing hospital
in 2024).

**Nebraska changes since 2012–2016.** Eleven hospitals that delivered in all five
of those years no longer do: Aurora, Bellevue, Broken Bow, Cozad, Fairbury,
Falls City, Grant, Henderson, Imperial, Neligh and St. Paul. Two now deliver that the
earlier list didn't have as delivering: Grand Island Regional (new) and Kearney
Regional.

**Recent closures across the border.** Winner SD (March 2025), Marysville KS
(end of 2024), Sabetha KS (May 2026) and CHI Health Mercy Council Bluffs IA
(August 2026).

**Uncertain:** none. Five hospitals started out uncertain, and phone calls on
2026-12-31 settled them: Osceola and Washington KS deliver; Norton KS, Hanover KS
and Hamburg IA do not.

## Limitations

- **"Today" is not 2018–2024.** The recent low-birth-weight data cover
  2018–2024, but this list is a snapshot of December 2026. Some units closed
  during or after those years. The `ended` column records the month where we
  found it, but for most closures we don't have a date. The drive-time phase
  must decide how to handle this.
- **Evidence varies.** Many hospital web pages carry no date. For a few large
  hospitals the only evidence is the 2025 CMS count, so a closure during 2026
  that made no news we found would be missed.
- **NPQIC's list is undated and partly out of date.** It still names Neligh, whose
  own site sends deliveries to Norfolk. Also, 22 Nebraska hospitals marked "not
  delivering" rest on not being on it plus CMS records, not on a statement from
  the hospital. Twelve border hospitals rest on the CMS code alone.
- **Phone calls are not published sources.** A reader can't look them up, so each
  one is recorded with its date in the evidence table.
- **Small volumes.** Five delivering hospitals had too few 2025 deliveries for CMS to
  publish. Units that small can open and close from year to year.
- Freestanding birth centers and home births are not included.
- Four delivering hospitals are placed at their town center: Pender, Sidney,
  Fairfax MO and Pine Ridge SD.
