"""Turn the OpenStreetMap downloads into a road network Valhalla can route on.

Run with:  uv run python -m src.roads

Steps, in plain terms:
1. Trim. The state files hold everything on the map (buildings, rivers, shops).
   We keep only roads, plus rules like "no left turn", inside a box around
   Nebraska and the hospitals in our lists.
2. Merge. A road that crosses a state line is in both states' files. Merging
   into one file and dropping the duplicates keeps those roads connected.
3. Build. Valhalla turns the merged file into its own format ("tiles"), giving
   every road segment a speed from its speed limit or, where none is mapped,
   from its road type and surface.

Finished steps are skipped on the next run. Delete data/processed/valhalla/ to
start over.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import osmium
import pandas as pd
from osmium.filter import KeyFilter
from osmium.osm import RELATION, WAY

from src.download import OSM_DATE, OSM_STATES, RAW

PROCESSED = RAW.parent / "processed"
WORK = PROCESSED / "valhalla"
MERGED = WORK / f"roads-{OSM_DATE}.osm.pbf"
CONFIG = WORK / "valhalla.json"
TILES = WORK / "tiles"
MARGIN = 0.5  # degrees (roughly 25-35 miles) of extra road around the outermost points

# Map features tagged "highway" that a car can't drive on.
NOT_FOR_CARS = {
    "footway", "path", "cycleway", "steps", "pedestrian", "bridleway", "corridor",
    "proposed", "construction", "abandoned", "razed", "platform", "raceway", "elevator",
}


def study_box() -> tuple[float, float, float, float]:
    """West, south, east, north limits: every start point and hospital, plus the margin."""
    files = ("blockgroups_2020.csv", "hospitals_2012_2016.csv", "hospitals_current.csv")
    pts = pd.concat([pd.read_csv(PROCESSED / f, usecols=["lon", "lat"]) for f in files])
    return (pts.lon.min() - MARGIN, pts.lat.min() - MARGIN, pts.lon.max() + MARGIN, pts.lat.max() + MARGIN)


def trim(source: Path, dest: Path, box: tuple[float, float, float, float]) -> int:
    """Copy drivable roads inside the box, and turn rules between them, to dest."""
    west, south, east, north = box

    def inside(node) -> bool:
        loc = node.location
        return loc.valid() and west <= loc.lon <= east and south <= loc.lat <= north

    kept: set[int] = set()
    # BackReferenceWriter also copies the points (nodes) that the kept roads run through.
    with osmium.BackReferenceWriter(dest, ref_src=source, overwrite=True, remove_tags=False) as out:
        roads = osmium.FileProcessor(source, WAY | osmium.osm.NODE).with_locations().with_filter(
            osmium.filter.EntityFilter(WAY)).with_filter(KeyFilter("highway"))
        for way in roads:
            if way.tags["highway"] in NOT_FOR_CARS or len(way.nodes) < 2:
                continue
            if inside(way.nodes[0]) or inside(way.nodes[-1]):
                out.add_way(way)
                kept.add(way.id)
        for rel in osmium.FileProcessor(source, RELATION).with_filter(KeyFilter("restriction")):
            if all(m.ref in kept for m in rel.members if m.type == "w"):
                out.add_relation(rel)
    return len(kept)


def merge(parts: list[Path]) -> None:
    reader = osmium.MergeInputReader()
    for part in parts:
        reader.add_file(str(part))
    if MERGED.exists():
        MERGED.unlink()
    with osmium.SimpleWriter(str(MERGED)) as out:
        reader.apply(out, simplify=True)  # sorts everything and drops duplicates


def build() -> None:
    tool = "valhalla_build_config"
    bin_dir = Path(sys.executable).parent
    made = subprocess.run(
        [str(bin_dir / tool), "--mjolnir-tile-dir", str(TILES)], check=True, capture_output=True, text=True
    )
    config = json.loads(made.stdout)
    # Let one request cover all of Nebraska: up to 1,000 km apart, any number of pairs we need.
    config["service_limits"]["auto"].update(max_matrix_distance=1_000_000.0, max_matrix_location_pairs=1_000_000)
    config["mjolnir"]["tile_extract"] = ""
    CONFIG.write_text(json.dumps(config, indent=1))
    # Its messages (thousands of lines) go to a log file; read that if this step fails.
    with (WORK / "build.log").open("w") as log:
        subprocess.run([str(bin_dir / "valhalla_build_tiles"), "-c", str(CONFIG), str(MERGED)],
                       check=True, stdout=log, stderr=subprocess.STDOUT)


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    if not MERGED.exists():
        box = study_box()
        print("  study box (west, south, east, north):", ", ".join(f"{x:.2f}" for x in box))
        parts = []
        for state in OSM_STATES:
            part = WORK / f"{state}.osm.pbf"
            parts.append(part)
            n = trim(RAW / "osm" / f"{state}-{OSM_DATE}.osm.pbf", part, box)
            print(f"  {state}: kept {n:,} roads", flush=True)
        merge(parts)
        for part in parts:
            part.unlink()
    print(f"  merged roads: {MERGED.stat().st_size / 1e6:.0f} MB")
    if not any(TILES.rglob("*.gph")):
        print("  building the road network (several minutes)...", flush=True)
        build()
    print(f"  ready: {sum(1 for _ in TILES.rglob('*.gph')):,} tiles in {TILES.relative_to(PROCESSED.parent.parent)}")


if __name__ == "__main__":
    main()
