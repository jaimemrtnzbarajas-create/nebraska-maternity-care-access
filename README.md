# Nebraska Maternity Care Access

**Question.** Where in Nebraska do women of reproductive age live farthest (by
drive time) from a hospital that delivers babies, and are longer drive times
associated with later prenatal care or worse birth outcomes?

**Status.** Phase 5: drive times calculated. Their link to birth outcomes hasn't been analyzed yet.

## Why this matters

Many Nebraska counties have no hospital or birth center offering obstetric care
and no obstetric providers, which March of Dimes defines as a "maternity care
desert." This project measures how far people actually live from delivery care
and describes what the data does and does not show about that distance and
prenatal care or birth outcomes.

## How to reproduce

You need [git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/) and
`make` (on Windows: `winget install astral-sh.uv` and
`winget install ezwinports.make`, or run `make` from Git Bash).

```
git clone https://github.com/jaimemrtnzbarajas-create/nebraska-maternity-care-access.git
cd nebraska-maternity-care-access
uv sync                 # installs Python 3.12 and the exact package versions in uv.lock
cp .env.example .env    # then add your API keys to .env
make all                # download, clean, analyze, and rebuild every figure and the map
```

## Repository layout

| Path | What lives there | In git? |
|---|---|---|
| `data/raw/` | Downloads exactly as published | No (re-downloaded by `make download`) |
| `data/processed/` | Cleaned tables built from raw data | No (rebuilt by `make`) |
| `data/manual/` | Hand-built tables, each row with a `source_url` | Yes |
| `data/SOURCES.md` | Where every dataset came from | Yes |
| `src/` | Pipeline scripts | Yes |
| `docs/decisions/` | Why each data source and method was chosen | Yes |
| `notebooks/` | Exploration only; the pipeline never depends on a notebook | Yes |
| `figures/` | Charts | Yes, so readers see them on GitHub |
| `outputs/` | Result tables and the map | Yes, same reason |

## Data sources

See [`data/SOURCES.md`](data/SOURCES.md). `make download` (or
`uv run python -m src.download`) fetches every source into `data/raw/`
exactly as published. Each folder there gets a `manifest.json` with the URL,
download time and a SHA-256 fingerprint of each file, so you can tell if a
publisher later changes a file. Census data needs a free API key in `.env`.

## Cleaning

`make clean_data` turns the raw files into tidy CSVs in `data/processed/`
(described in [`docs/data-dictionary.md`](docs/data-dictionary.md)). County
tables are read out of the Nebraska PDFs with `pdfplumber`. Each step checks
itself against a total the publisher printed (for example, the 93 counties
must add up to the report's STATE row), and the pipeline stops if a check
fails.

## Methods

**Delivering hospitals, 2012–2016** (`uv run python -m src.hospitals`). We
start from CMS's list of hospitals and its obstetric-services flag, then check
each Nebraska hospital against the state's count of births that happened in
its town each year: it counts as delivering only if both agree (at least 10
births). Hospitals just over the state line are included, because Nebraskans
near the border may deliver there. Addresses are placed on the map with the
Census Geocoder. Details and limitations:
[`docs/decisions/phase4-hospitals.md`](docs/decisions/phase4-hospitals.md).

**Delivering hospitals today** (`uv run python -m src.hospitals_current`).
Each hospital was checked by hand in December 2026 against its website, news,
Nebraska's list of birthing hospitals or a phone call, and compared with 2025
deliveries reported to CMS. Where sources conflict it is marked "uncertain".
Details: [`docs/decisions/phase4b-hospitals-current.md`](docs/decisions/phase4b-hospitals-current.md).

**Drive times** (`uv run python -m src.roads`, then `src.hospital_lists` and
`src.drive_times`). For each of Nebraska's 1,648 Census block groups we find the
fastest drive, without traffic, from the point where its population is centered
to the nearest hospital that delivered babies in each period. Routes come from
[Valhalla](https://github.com/valhalla/valhalla) running on OpenStreetMap roads
(© OpenStreetMap contributors, ODbL). Averages are weighted by the number of
women aged 15–44. Details, checks and limitations:
[`docs/decisions/phase5-drive-times.md`](docs/decisions/phase5-drive-times.md).

_To come: statistical approach._

## Small numbers and suppression

We follow each publisher's suppression rules, never try to recover
suppressed values, and pool years or group counties (for example by rurality)
when counts are too small to report. The strictest rule we have agreed to is
CDC WONDER's: no number, rate or chart value based on 9 or fewer births is
shown anywhere in this project. Details of each source's rules are in
`data/SOURCES.md`. How we pool and group comes in the analysis phase.

## Limitations

_To come._ Findings are associations, not evidence that distance causes any
outcome.

## License

Code is released under the [MIT License](LICENSE). Data keeps the terms of its
original publisher, listed in `data/SOURCES.md`.
