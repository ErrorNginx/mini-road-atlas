"""PDF page -> PNG preview (pymupdf), default 150 dpi.

Usage: python -m render.preview <in.pdf> <out.png> [--dpi 150] [--page 0]
       [--clip x0,y0,x1,y1]   (clip in PDF points, for close-ups)
"""
from __future__ import annotations

import argparse
import sys

import pymupdf


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("png")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--page", type=int, default=0)
    ap.add_argument("--clip", default="")
    a = ap.parse_args()
    with pymupdf.open(a.pdf) as doc:
        page = doc[a.page]
        clip = pymupdf.Rect(*map(float, a.clip.split(","))) if a.clip else None
        page.get_pixmap(dpi=a.dpi, clip=clip).save(a.png)
    print(f"wrote {a.png}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
