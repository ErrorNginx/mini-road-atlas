"""Close-up PNGs of the densest map areas, for the label review rounds (docs/LABEL_ITERATIONS.md).

    python -m render.closeups <out_dir> [--tag before] [--dpi 200]

For each city in CITIES: its primary page comes from carto.place_index, the crop is a
square of 2 x HALF_IN inches centred on the city's label in output/atlas.pdf.
Also writes the whole overview page. File names: <city>_<tag>.png, overview_<tag>.png.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "output" / "atlas.pdf"
CITIES = [("Boston", "MA"), ("Providence", "RI"), ("Hartford", "CT")]
HALF_IN = 1.6
OVERVIEW_PAGE = 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--tag", default="")
    ap.add_argument("--dpi", type=int, default=200)
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    suffix = f"_{a.tag}" if a.tag else ""
    with psycopg.connect() as con, pymupdf.open(PDF) as doc:
        for name, st in CITIES:
            row = con.execute("""SELECT page_no FROM carto.place_index
                                 WHERE name = %s AND state = %s AND is_primary""", (name, st)).fetchone()
            if not row:
                print(f"  {name}, {st}: not in the index")
                continue
            page = doc[row[0] - 1]
            hits = page.search_for(name)
            if not hits:
                print(f"  {name}, {st}: label not printed on page {row[0]}")
                continue
            hit = max(hits, key=lambda r: r.height)  # the city label, not a smaller namesake
            c, h = hit.tl + (hit.br - hit.tl) / 2, HALF_IN * 72
            clip = pymupdf.Rect(c.x - h, c.y - h, c.x + h, c.y + h) & page.rect
            target = out / f"{name.lower()}{suffix}.png"
            page.get_pixmap(dpi=a.dpi, clip=clip).save(target)
            print(f"  {target} (page {row[0]})")
        target = out / f"overview{suffix}.png"
        doc[OVERVIEW_PAGE - 1].get_pixmap(dpi=110).save(target)
        print(f"  {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
