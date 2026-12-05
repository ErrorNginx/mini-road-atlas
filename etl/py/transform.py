"""03_transform: build schema carto from raw (SQL files in order + pages.py).

Usage: python -m etl.py.transform
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

from etl.py import config as cfgmod
from etl.py import pages

SQL = Path(__file__).resolve().parents[1] / "sql"


SRID = None  # EPSG code of atlas.crs, passed to every SQL file as :srid


def psql(file: str, **vars) -> None:
    vars.setdefault("srid", SRID)
    cmd = ["psql", "-v", "ON_ERROR_STOP=1", "-q", "-X", "-f", str(SQL / file)]
    for k, v in vars.items():
        cmd[1:1] = ["-v", f"{k}={v}"]
    t = time.time()
    subprocess.run(cmd, check=True)
    print(f"  {file:24} {time.time() - t:6.1f}s")


def main() -> int:
    global SRID
    cfg = cfgmod.load()
    SRID = cfg.srid
    f = cfg.filters
    states = ",".join(r.code for r in cfg.enabled_regions)
    print(f"transform for: {states} in {cfg.crs}")
    psql("10_carto_init.sql")
    psql("20_boundaries.sql", states=states)
    psql("30_roads.sql", simplify_m=f["overview_simplify_m"], display_m=f["display_simplify_m"])
    psql("40_places.sql", rank_breaks=",".join(map(str, cfg.rank_breaks)),
         force_spacing_m=cfg.force_label_spacing_m)
    psql("50_poi.sql", poi_max_dist_m=f["poi_max_dist_m"], fuel_max_dist_m=f["fuel_max_dist_m"],
         fuel_min_spacing_m=f["fuel_min_spacing_m"])
    psql("60_water.sql", water_min_area_m2=f["water_min_area_m2"],
         display_m=f["display_simplify_m"])
    psql("70_byways.sql")
    t = time.time()
    pages.main()
    print(f"  {'pages.py':24} {time.time() - t:6.1f}s")
    psql("80_grid_cells.sql")
    psql("90_place_index.sql", max_rank_shown=cfg.max_rank_shown)
    psql("99_finalize.sql")
    return 0


if __name__ == "__main__":
    sys.exit(main())
