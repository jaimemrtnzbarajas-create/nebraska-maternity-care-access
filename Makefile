# Rebuild everything from scratch with:  make all
#
# Each target is a stub for now. In later phases each one will run a script in
# src/ (for example `$(PY) -m src.download`). Targets list what they depend on,
# so `make` only reruns steps whose inputs changed.

PY ?= uv run python

.PHONY: all download clean_data analyze figures map clean help

all: download clean_data analyze figures map  ## Run the full pipeline

download:  ## Fetch raw data into data/raw/ (needs CENSUS_API_KEY in .env)
	$(PY) -m src.download

clean_data: download  ## Tidy raw data into data/processed/
	$(PY) -m src.clean
	$(PY) -m src.hospitals
	$(PY) -m src.hospitals_current

analyze: clean_data  ## Drive times, summaries and models into outputs/
	$(PY) -m src.roads
	$(PY) -m src.hospital_lists
	$(PY) -m src.drive_times
	@echo "[analyze] summaries and models not implemented yet"

figures: analyze  ## Charts into figures/
	@echo "[figures] not implemented yet"

map: analyze  ## Interactive map into outputs/
	@echo "[map] not implemented yet"

clean:  ## Delete generated data and outputs (keeps data/manual/)
	$(PY) -c "import pathlib, shutil; [shutil.rmtree(p) if p.is_dir() else p.unlink() for d in ('data/raw','data/processed','figures','outputs') for p in pathlib.Path(d).iterdir() if p.name != '.gitkeep']"

help:  ## List targets
	@grep -E '^[a-z_]+:.*##' Makefile | sed 's/:.*##/ :/'
