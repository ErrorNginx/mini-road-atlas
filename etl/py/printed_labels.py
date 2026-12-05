"""Load output/pages/labels.json (written by render/render_atlas.py) into
carto.printed_labels, then run etl/sql/95_index_printed.sql: the city index keeps only
places whose label QGIS really printed (PRD §8.5). Run by `make render`."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[2]
LABELS = ROOT / "output" / "pages" / "labels.json"


def main() -> int:
    data = json.loads(LABELS.read_text())
    rows = [(int(p), int(fid)) for p, fids in data["places"].items() for fid in fids]
    with psycopg.connect() as con:
        con.execute("DROP TABLE IF EXISTS carto.printed_labels")
        con.execute("""CREATE TABLE carto.printed_labels (
                         page_no int NOT NULL, place_id bigint NOT NULL,
                         PRIMARY KEY (page_no, place_id))""")
        with con.cursor().copy("COPY carto.printed_labels FROM STDIN") as cp:
            for r in rows:
                cp.write_row(r)
    subprocess.run(["psql", "-v", "ON_ERROR_STOP=1", "-q", "-X",
                    "-f", str(ROOT / "etl" / "sql" / "95_index_printed.sql")], check=True)
    with psycopg.connect() as con:
        cand, printed, primary = con.execute(
            """SELECT count(DISTINCT place_id), count(DISTINCT place_id) FILTER (WHERE printed),
                      count(*) FILTER (WHERE is_primary) FROM carto.place_index""").fetchone()
        missing = con.execute(
            """SELECT pl.state, pl.name, pl.rank, pl.population FROM carto.places pl
               WHERE pl.place_id IN (SELECT place_id FROM carto.place_index)
                 AND NOT EXISTS (SELECT 1 FROM carto.place_index i
                                 WHERE i.place_id = pl.place_id AND i.printed)
               ORDER BY pl.state, pl.rank, pl.name""").fetchall()
    out = ROOT / "output" / "unprinted_places.tsv"
    out.write_text("state\tname\trank\tpopulation\n"
                   + "".join(f"{s}\t{n}\t{r}\t{p}\n" for s, n, r, p in missing))
    print(f"printed labels: {len(rows)} on {len(data['places'])} pages; index: {primary} entries "
          f"({cand - printed} of {cand} shown places not printed for lack of room: {out.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
