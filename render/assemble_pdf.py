"""05_assemble: cover + map pages + city index + legend + data sources -> output/atlas.pdf.

Page order (PRD §5): 1 cover, 2 overview, 3..n state pages (numbers from
carto.atlas_pages.page_no, rendered by QGIS), then the city index, the legend and the
data-sources page. Index and back matter come AFTER the maps, so map page numbers never
shift when the index grows to more pages.

Cover, index and data-sources pages are drawn with reportlab using the same Noto Sans
TTF files as QGIS (embedded as subsets).
Usage: python -m render.assemble_pdf
"""
from __future__ import annotations

import io
import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import psycopg
import pymupdf
from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from etl.py import config as cfgmod

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "output" / "pages"
OUT = ROOT / "output" / "atlas.pdf"
FONTS = ROOT / "qgis" / "fonts"
LABEL = "Portfolio demo — not client work"
W, H = letter  # 612 x 792 pt
MARGIN = 0.6 * 72
INK, MUTED, ACCENT = HexColor("#222222"), HexColor("#666666"), HexColor("#a8322d")

for name, file in (("NotoSans", "NotoSans-Regular.ttf"), ("NotoSans-Bold", "NotoSans-Bold.ttf"),
                   ("NotoSans-Italic", "NotoSans-Italic.ttf"),
                   ("NotoSans-Condensed", "NotoSans-Condensed.ttf")):
    pdfmetrics.registerFont(TTFont(name, str(FONTS / file)))


def footer(c: Canvas, page_no: int) -> None:
    c.setFont("NotoSans", 7)
    c.setFillColor(MUTED)
    c.drawString(MARGIN, 0.4 * 72, LABEL)
    c.drawRightString(W - MARGIN, 0.4 * 72, str(page_no))


# ------------------------------------------------------------------ cover
def cover_pdf(cfg: cfgmod.Config, build_date: str) -> bytes:
    buf = io.BytesIO()
    c = Canvas(buf, pagesize=letter, initialFontName="NotoSans", initialFontSize=10)
    c.setFillColor(ACCENT)
    c.rect(0, H - 2.2 * 72, W, 0.12 * 72, stroke=0, fill=1)
    title, _, subtitle = cfg.title.partition(" — ")
    c.setFillColor(INK)
    c.setFont("NotoSans-Bold", 34)
    c.drawString(MARGIN, H - 3.4 * 72, title)
    if subtitle:
        c.setFont("NotoSans", 20)
        c.drawString(MARGIN, H - 3.9 * 72, subtitle)
    c.setFont("NotoSans", 13)
    y = H - 4.8 * 72
    for r in cfg.enabled_regions:
        c.drawString(MARGIN, y, r.name)
        y -= 20
    c.setFont("NotoSans", 10)
    c.setFillColor(MUTED)
    c.drawString(MARGIN, 2.0 * 72, f"Built {build_date} from public data: US Census Bureau "
                 f"TIGER/Line {cfg.tiger_year}, ACS 5-year {cfg.acs_year},")
    c.drawString(MARGIN, 2.0 * 72 - 14, "OpenStreetMap (ODbL), FHWA America's Byways. "
                 "Not for navigation.")
    c.setFillColor(ACCENT)
    c.setFont("NotoSans-Bold", 14)
    c.drawString(MARGIN, 1.3 * 72, LABEL)
    c.showPage()
    c.save()
    return buf.getvalue()


# ------------------------------------------------------------------ index
def index_rows() -> list[tuple[str, str, int, str]]:
    with psycopg.connect() as con, con.cursor() as cur:
        cur.execute("SELECT count(*) FROM carto.place_index WHERE printed IS NULL")
        if cur.fetchone()[0]:
            raise SystemExit("carto.place_index has no printed-label data: run `make render` "
                             "after `make transform`")
        cur.execute("""SELECT name, state, page_no, cell_label FROM carto.place_index
                       WHERE is_primary ORDER BY lower(name), state""")
        return cur.fetchall()


def index_pdf(rows, first_page_no: int, cols: int = 3) -> tuple[bytes, int]:
    """City index, `cols` columns, as many pages as needed. Returns (pdf, page_count)."""
    buf = io.BytesIO()
    c = Canvas(buf, pagesize=letter, initialFontName="NotoSans", initialFontSize=10)
    size, lead = 8.0, 11.0
    top = H - MARGIN - 0.75 * 72
    bottom = 0.8 * 72
    gutter = 0.25 * 72
    col_w = (W - 2 * MARGIN - (cols - 1) * gutter) / cols
    per_col = int((top - bottom) // lead)
    per_page = per_col * cols
    pages = max(1, -(-len(rows) // per_page))
    for p in range(pages):
        c.setFillColor(INK)
        c.setFont("NotoSans-Bold", 18)
        c.drawString(MARGIN, H - MARGIN - 0.25 * 72, "City Index" + (" (continued)" if p else ""))
        c.setFont("NotoSans", 7.5)
        c.setFillColor(MUTED)
        c.drawString(MARGIN, H - MARGIN - 0.5 * 72,
                     "Name, state ..... page  grid cell (column letter - row number)")
        chunk = rows[p * per_page:(p + 1) * per_page]
        for i, (name, st, page_no, cell) in enumerate(chunk):
            col, row = divmod(i, per_col)
            x = MARGIN + col * (col_w + gutter)
            y = top - row * lead
            left = f"{name}, {st}"
            right = f"{page_no}  {cell}"
            c.setFillColor(INK)
            c.setFont("NotoSans", size)
            c.drawString(x, y, left)
            c.drawRightString(x + col_w, y, right)
            lw = pdfmetrics.stringWidth(left, "NotoSans", size)
            rw = pdfmetrics.stringWidth(right, "NotoSans", size)
            c.setFillColor(MUTED)
            dots_x0, dots_x1 = x + lw + 3, x + col_w - rw - 3
            if dots_x1 > dots_x0:
                c.setFont("NotoSans", size)
                dot_w = pdfmetrics.stringWidth(". ", "NotoSans", size)
                c.drawString(dots_x0, y, ". " * int((dots_x1 - dots_x0) // dot_w))
        footer(c, first_page_no + p)
        c.showPage()
    c.save()
    return buf.getvalue(), pages


# ------------------------------------------------------------------ data sources
def sources_from_markdown() -> list[dict]:
    """Rows of the table in DATA_SOURCES.md (single source for license texts)."""
    md = (ROOT / "DATA_SOURCES.md").read_text() if (ROOT / "DATA_SOURCES.md").exists() else ""
    lines = [l for l in md.splitlines() if l.startswith("|")]
    if len(lines) < 3:
        raise SystemExit("DATA_SOURCES.md: table not found")
    head = [h.strip() for h in lines[0].strip("|").split("|")]
    rows = []
    for l in lines[2:]:
        cells = [re.sub(r"`", "", x.strip()) for x in l.strip("|").split("|")]
        rows.append(dict(zip(head, cells)))
    return rows


def wrap(text: str, font: str, size: float, width: float) -> list[str]:
    out, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if pdfmetrics.stringWidth(trial, font, size) <= width:
            line = trial
        else:
            if line:
                out.append(line)
            line = word
    if line:
        out.append(line)
    return out


def sources_pdf(page_no: int, build_date: str) -> bytes:
    buf = io.BytesIO()
    c = Canvas(buf, pagesize=letter, initialFontName="NotoSans", initialFontSize=10)
    c.setFillColor(INK)
    c.setFont("NotoSans-Bold", 18)
    c.drawString(MARGIN, H - MARGIN - 0.25 * 72, "Data Sources and Licenses")
    y = H - MARGIN - 0.75 * 72
    width = W - 2 * MARGIN
    intro = ("Map data © OpenStreetMap contributors, available under the Open Database "
             "License (ODbL): openstreetmap.org/copyright. US Census Bureau TIGER/Line and "
             "Cartographic Boundary files and ACS estimates, and FHWA America's Byways, are "
             "US government works in the public domain.")
    c.setFont("NotoSans", 9)
    for l in wrap(intro, "NotoSans", 9, width):
        c.drawString(MARGIN, y, l)
        y -= 12
    y -= 8
    for r in sources_from_markdown():
        c.setFont("NotoSans-Bold", 9)
        c.setFillColor(INK)
        for l in wrap(r.get("Source", ""), "NotoSans-Bold", 9, width):
            c.drawString(MARGIN, y, l)
            y -= 12
        c.setFont("NotoSans", 8)
        c.setFillColor(MUTED)
        detail = (f"Vintage: {r.get('Vintage', '')} · License: {r.get('License', '')} · "
                  f"Attribution: {r.get('Attribution text', '')}")
        for l in wrap(detail, "NotoSans", 8, width):
            c.drawString(MARGIN, y, l)
            y -= 10.5
        y -= 6
    y -= 6
    c.setFillColor(INK)
    c.setFont("NotoSans", 8)
    for l in wrap("Fonts: Noto Sans, SIL Open Font License 1.1. Code: MIT License. "
                  f"Built {build_date}. This atlas is a {LABEL.lower()}; it is not intended "
                  "for navigation.", "NotoSans", 8, width):
        c.drawString(MARGIN, y, l)
        y -= 10.5
    footer(c, page_no)
    c.showPage()
    c.save()
    return buf.getvalue()


# ------------------------------------------------------------------ assemble
def map_pages() -> list[tuple[int, Path]]:
    files = sorted(PAGES.glob("p_*.pdf"))
    if not files:
        raise SystemExit("no rendered pages in output/pages (make render)")
    return [(int(f.stem[2:]), f) for f in files]


def atlas_page_meta() -> dict[int, tuple[str, str | None, str]]:
    with psycopg.connect() as con, con.cursor() as cur:
        cur.execute("SELECT page_no, kind, state, title FROM carto.atlas_pages ORDER BY page_no")
        return {r[0]: (r[1], r[2], r[3]) for r in cur.fetchall()}


def main() -> int:
    cfg = cfgmod.load()
    build_date = date.today().isoformat()
    meta = atlas_page_meta()
    maps = map_pages()
    nums = [n for n, _ in maps]
    if nums != sorted(meta):
        raise SystemExit(f"rendered pages {nums} do not match carto.atlas_pages {sorted(meta)}; "
                         "run make render")

    writer = PdfWriter()
    writer.append(PdfReader(io.BytesIO(cover_pdf(cfg, build_date))))
    writer.add_outline_item(title="Cover", page_number=0)
    state_parent = {}
    for n, f in maps:
        idx = len(writer.pages)
        writer.append(PdfReader(str(f)))
        kind, state, title = meta[n]
        if kind == "overview":
            writer.add_outline_item(title="Overview", page_number=idx)
        else:
            if state not in state_parent:
                name = next(r.name for r in cfg.regions if r.code == state)
                state_parent[state] = writer.add_outline_item(title=name, page_number=idx)
            if title != next(r.name for r in cfg.regions if r.code == state):
                writer.add_outline_item(title=title, page_number=idx, parent=state_parent[state])

    first_back = len(writer.pages) + 1
    rows = index_rows()
    idx_bytes, idx_pages = index_pdf(rows, first_back)
    writer.add_outline_item(title="City Index", page_number=len(writer.pages))
    writer.append(PdfReader(io.BytesIO(idx_bytes)))

    writer.add_outline_item(title="Legend", page_number=len(writer.pages))
    writer.append(PdfReader(str(PAGES / "legend.pdf")))
    writer.add_outline_item(title="Data Sources and Licenses", page_number=len(writer.pages))
    writer.append(PdfReader(io.BytesIO(sources_pdf(len(writer.pages) + 1, build_date))))

    states = ", ".join(r.name for r in cfg.enabled_regions)
    writer.add_metadata({
        "/Title": cfg.title,
        "/Author": "Agus M.",
        "/Subject": f"Portfolio demo — road atlas of {states}",
        "/Keywords": "portfolio demo, road atlas, QGIS, PostGIS, TIGER, OpenStreetMap",
        "/Creator": "mini-road-atlas pipeline (QGIS + reportlab + pypdf)",
        "/CreationDate": datetime.now(timezone.utc).strftime("D:%Y%m%d%H%M%S+00'00'"),
    })
    writer.page_mode = "/UseOutlines"
    for page in writer.pages:
        page.compress_content_streams()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    raw = io.BytesIO()
    writer.write(raw)
    # Every QGIS page embeds its own full copy of the Noto fonts; subset them and
    # de-duplicate identical objects across pages (pymupdf), then write.
    doc = pymupdf.open(stream=raw.getvalue(), filetype="pdf")
    doc.subset_fonts()
    doc.save(str(OUT), garbage=4, deflate=True, use_objstms=1)
    doc.close()

    summary = {"file": str(OUT.relative_to(ROOT)), "pages": len(writer.pages),
               "map_pages": nums, "index_pages": idx_pages, "index_entries": len(rows),
               "size_bytes": OUT.stat().st_size, "built": build_date}
    (ROOT / "output" / "assemble_log.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"wrote {summary['file']}: {summary['pages']} pages "
          f"(maps {nums[0]}–{nums[-1]}, index {idx_pages} p, {len(rows)} entries), "
          f"{summary['size_bytes'] / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
