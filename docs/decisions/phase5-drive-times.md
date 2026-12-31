# Phase 5: Drive times to a delivering hospital

Run 2026-12-31. Code: `src/roads.py`, `src/hospital_lists.py`, `src/drive_times.py`.

## Decisions

| Question | Choice | Why |
|---|---|---|
| Routing tool | Valhalla, run locally on OpenStreetMap roads (chosen by the project author) | Free, uses mapped speed limits, and installs with uv on Windows, Mac and Linux. OSRM's Python package has no Windows version. Census road files have no speed limits or one-way streets. |
| Hospital list for 2018–2024 low birth weight | Two lists, August 2018 and end of 2024 (chosen by the project author) | Most closures have no exact date. Two dated lists bracket the period; results are reported for both. |
| Hospital list for 2012–2016 outcomes | A drive time for each year, then the five-year average | Two hospitals (Papillion, Tecumseh) delivered only in 2012 and 2013. |
| Starting point | Population-weighted center of each 2020 block group (1,648) | Where people live, not the middle of the land. The same method, with larger areas, is used in a [2024 national study](https://pmc.ncbi.nlm.nih.gov/articles/PMC11080172/). |
| Traffic | None | One number that holds at any time of day, as in that study. |
| Cutoffs | 30 and 60 minutes | Used in that study. |

## Method

1. **Roads.** OpenStreetMap as of January 1, 2026, for Nebraska and its six
   neighbors. We keep drivable roads in a box around the study area, merge the
   states, and build a Valhalla network. The same roads are used for every
   period, so changes over time come only from hospitals opening or closing.
2. **Hospital lists by period** (`hospital_lists.csv`).
   - *2018, Nebraska:* the state's list of 54 birthing facilities (August 2018),
     minus Schuyler and Tecumseh, where the state recorded almost no births
     in 2014–2016. The list is about newborn hearing screening, so being on it
     doesn't prove a delivery unit.
   - *2018, border:* hospitals flagged for obstetrics in CMS's December 2018
     file, except Norton KS, whose own history says it brought deliveries back later.
   - *End of 2024:* hospitals delivering today, plus those known to have closed
     after November 2024.
3. **Routes.** For each block group, the fastest drive to every hospital within
   250 km that delivered in any period; the smallest time wins. Trips start and
   end on public streets.
4. **Summaries.** Weighted by the number of women aged 15–44 (2020 Census).

## Results

| Hospitals | Average drive | Over 30 min | Over 60 min |
|---|---|---|---|
| 2012–2016 average | 8.7 min | 8,678 (2.3%) | 315 (0.1%) |
| August 2018 | 9.1 min | 10,826 (2.8%) | 773 (0.2%) |
| End of 2024 | 10.2 min | 13,961 (3.7%) | 1,581 (0.4%) |
| Today | 10.2 min | 14,186 (3.7%) | 1,581 (0.4%) |

Counts are women aged 15–44, out of 381,068 in 2020. Population is held at 2020
in every row. Longest county averages today: Loup (84 min), Blaine (81),
Hooker (67), Thomas (66), Valley (64), Garfield and Grant (63).

## Checks

- **Times agree with Google Maps.** The project author looked up eight sample
  drives on December 31, 2026 (`data/manual/drive_time_checks.csv`). On the seven
  without a traffic note, Google's times total 4% more than Valhalla's; the average
  gap is about 2 minutes. The eighth, in the Omaha area, was 18 minutes against
  13, and Google said it included traffic. Distances match within 0.3 miles,
  except that one (7.6 against 7.1).
- **A second tool runs slow.** OSRM, with its default car settings, gives times
  about 28% longer than Valhalla on drives over 15 minutes, and about 22% longer
  than Google on those seven. Its default assumes cars go at 80% of the speed limit.
- **We did not adjust the times.** Eight drives are too few to set a correction.
  Instead, we show how the counts change if every drive took longer:

  | Women 15–44 over 30 min | As calculated | 5% longer | 10% longer |
  |---|---|---|---|
  | 2012–2016 average | 8,678 | 9,593 | 11,378 |
  | August 2018 | 10,826 | 11,797 | 13,604 |
  | End of 2024 | 13,961 | 14,918 | 18,258 |
  | Today | 14,186 | 15,143 | 18,335 |

  The counts are sensitive to the exact cutoff, but the increase over time holds
  in every column.
- **The ranking is solid.** The two tools almost agree on the order of places
  from nearest to farthest (rank correlation 0.99 for block groups).
- **Unconfirmed border hospitals barely matter.** Adding or dropping them changes
  the number of women over 30 minutes by about 400 at most in 2018, and by 111 in 2016.
- **Two problems found and fixed.** (1) Some starting points snapped to private
  lanes with no legal way out; trips now start on public streets. (2) Methodist
  Hospital in Omaha was placed at its main campus, but its births are at
  Methodist Women's Hospital, about 9 miles west.

## Limitations

- Drive time is to the nearest delivering hospital, not the one a woman used.
- Times may run a few percent short, and more in Omaha and Lincoln at busy hours.
- No weather, traffic, gravel-road conditions or time getting to the car.
- The road leading from a home to the nearest public street isn't counted.
  Half of block group centers are within 31 meters of one, and the farthest is 3.3 km.
- Broken Bow is on neither the 2018 nor the 2024 list, but it delivered for part
  of the time between (its unit closed in August 2021). Drive times for Custer
  County and its neighbors are too long for that part of the period.
- For the end of 2024, a Nebraska unit that closed in 2025 or 2026 without our
  knowing the date would be missed. The state counted
  [43 birthing facilities in 2023](https://nebraskalegislature.gov/FloorDocs/108/PDF/Agencies/Health_and_Human_Services__Department_of/865_20241227-105357.pdf),
  the same number we have, but it doesn't name them.
- Border hospitals in 2018 rest mostly on CMS's flag, which can be out of date.
