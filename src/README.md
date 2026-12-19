# Source code

Pipeline scripts go here, one per step, run in order by the Makefile:

1. `download` : fetch raw data into `data/raw/`
2. `clean`    : tidy raw data into `data/processed/`
3. `analyze`  : drive times, summaries, models into `outputs/`
4. `figures`  : charts into `figures/`
5. `map`      : the interactive map into `outputs/`

Nothing is written yet; each script is added in its own phase.
