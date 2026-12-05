"""Compare two renders of the same page (e.g. native QGIS vs Docker).

Reports: embedded fonts, word positions (max shift in pt), pixel difference at 150 dpi,
and writes a diff image (changed pixels in red).
Usage: python -m render.compare_pdfs a.pdf b.pdf diff.png
"""
from __future__ import annotations

import sys

import pymupdf
from PIL import Image, ImageChops


def fonts(doc):
    return sorted({f[3] for p in doc for f in p.get_fonts()})


def words(page):
    return sorted((w[4], round(w[0], 1), round(w[1], 1)) for w in page.get_text("words"))


def main(a: str, b: str, out: str) -> int:
    da, db = pymupdf.open(a), pymupdf.open(b)
    print(f"fonts A: {fonts(da)}")
    print(f"fonts B: {fonts(db)}")
    wa, wb = words(da[0]), words(db[0])
    print(f"words: A={len(wa)} B={len(wb)} identical={wa == wb}")
    for x, y in [(x, y) for x, y in zip(wa, wb) if x[0] != y[0]][:10]:
        print(f"  text differs: {x} vs {y}")
    if len(wa) == len(wb):
        shift = max((abs(x[1] - y[1]) + abs(x[2] - y[2]) for x, y in zip(wa, wb)), default=0)
        print(f"max word position shift: {shift:.2f} pt")
    else:
        sa, sb = {w[0] for w in wa}, {w[0] for w in wb}
        print(f"only in A: {sorted(sa - sb)[:20]}  only in B: {sorted(sb - sa)[:20]}")
    ia = Image.frombytes("RGB", *(lambda p: ((p.width, p.height), p.samples))(da[0].get_pixmap(dpi=150)))
    ib = Image.frombytes("RGB", *(lambda p: ((p.width, p.height), p.samples))(db[0].get_pixmap(dpi=150)))
    diff = ImageChops.difference(ia, ib).convert("L").point(lambda v: 255 if v > 24 else 0)
    changed = diff.histogram()[255]
    total = ia.width * ia.height
    print(f"pixels differing (>24/255): {changed} of {total} ({100 * changed / total:.4f} %)")
    red = Image.new("RGB", ia.size, (255, 0, 0))
    Image.composite(red, ia.convert("L").convert("RGB"), diff).save(out)
    print(f"diff image: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
