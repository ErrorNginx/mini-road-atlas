"""Output tests on output/atlas.pdf (PRD §10.3). Skipped when the PDF has not been built.

Page count, page size/orientation, embedded fonts without fallback, vector (not rasterised)
map pages, OSM attribution, index vs map text and grid cell, file size (warning only).
`make qa` also writes output/qa_report.json (tests/conftest.py).
"""
import random
import unicodedata
from pathlib import Path

import pytest

pymupdf = pytest.importorskip("pymupdf")

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "output" / "atlas.pdf"
OSM_ATTRIBUTION = "OpenStreetMap contributors"
SAMPLE_SEED, SAMPLE_SIZE = 20261205, 10
WARN_PDF_MB = 25          # PRD §10.3: file size is reported, above this only a warning
CELL_TOLERANCE_PT = 6     # a label sits next to its dot; allow ~2 mm across a cell edge
SEARCH_FLAGS = pymupdf.TEXT_DEHYPHENATE | pymupdf.TEXT_MEDIABOX_CLIP  # expands "ﬁ" ligatures

pytestmark = pytest.mark.skipif(not PDF.exists(), reason="output/atlas.pdf not built (make atlas)")


@pytest.fixture(scope="module")
def doc():
    d = pymupdf.open(PDF)
    yield d
    d.close()


@pytest.fixture(scope="module")
def pages(q):
    return q("SELECT page_no, kind, orientation FROM carto.atlas_pages ORDER BY page_no")


@pytest.fixture(scope="module")
def q(request):
    psycopg = pytest.importorskip("psycopg")
    con = psycopg.connect(connect_timeout=5)
    con.autocommit = True
    request.addfinalizer(con.close)

    def run(sql, params=None):
        with con.cursor() as cur:
            cur.execute(sql, params or ())
            return cur.fetchall()
    return run


def index_page_count(doc, first_back: int) -> int:
    return sum(1 for i in range(first_back - 1, doc.page_count)
               if doc[i].get_text().lstrip().startswith("City Index"))


def test_page_count(doc, pages):
    n_maps = len(pages)
    last_map = max(p[0] for p in pages)
    n_index = index_page_count(doc, last_map + 1)
    assert n_index >= 1
    # cover + overview + state pages + index pages + legend + data sources
    assert doc.page_count == 1 + n_maps + n_index + 2


def test_page_size_and_orientation(doc, pages):
    for i in range(doc.page_count):
        r = doc[i].rect
        assert (round(r.width), round(r.height)) in {(612, 792), (792, 612)}, f"page {i + 1}: {r}"
    for page_no, kind, orientation in pages:
        r = doc[page_no - 1].rect
        got = "landscape" if r.width > r.height else "portrait"
        assert got == orientation, f"page {page_no} ({kind}) is {got}, atlas_pages says {orientation}"


def test_only_embedded_noto_fonts(doc):
    for i in range(doc.page_count):
        for xref, ext, ftype, name, *_ in doc[i].get_fonts():
            base = name.split("+")[-1]
            assert base.startswith("NotoSans"), f"page {i + 1}: unexpected font {name}"
            assert ext != "n/a", f"page {i + 1}: font {name} not embedded"


def test_osm_attribution_on_every_map_page(doc, pages):
    for page_no, *_ in pages:
        text = doc[page_no - 1].get_text()
        assert OSM_ATTRIBUTION in text and "openstreetmap.org/copyright" in text, \
            f"page {page_no}: OSM attribution missing"


def test_map_pages_are_vector(doc, pages):
    for page_no, *_ in pages:
        page = doc[page_no - 1]
        assert not page.get_images(), f"page {page_no}: contains raster images"
        assert "/Image" not in "".join(doc.xref_object(x) for x in page.get_contents()), \
            f"page {page_no}: inline image in content stream"
        assert len(page.get_text("words")) > 20, f"page {page_no}: almost no text"
        assert len(page.get_drawings()) > 100, f"page {page_no}: almost no vector drawings"


def test_sampled_index_entries_appear_on_their_page(doc, q):
    rows = q("""SELECT name, state, page_no, cell_label FROM carto.place_index
                WHERE is_primary ORDER BY place_id""")
    sample = random.Random(SAMPLE_SEED).sample(rows, min(SAMPLE_SIZE, len(rows)))
    # NFKC: Noto renders "fi" as the ligature U+FB01, so raw text shows "Smithﬁeld"
    text = {p: unicodedata.normalize("NFKC", doc[p - 1].get_text()) for _, _, p, _ in sample}
    missing = [(n, st, p) for n, st, p, _ in sample if n not in text[p]]
    assert not missing, f"index says these places are on a page where their name is not printed: {missing}"


def grid_cells(page) -> dict[str, "pymupdf.Rect"]:
    """Cell rectangles from the grid labels printed around the frame (A-H on top, 1-N left)."""
    W, H = page.rect.width, page.rect.height
    words = page.get_text("words")
    cols = sorted(((w[0] + w[2]) / 2, w[4]) for w in words
                  if len(w[4]) == 1 and w[4] in "ABCDEFGH" and w[3] < 0.15 * H)
    colw = cols[1][0] - cols[0][0]
    frame_left = cols[0][0] - colw / 2
    rows = sorted(((w[1] + w[3]) / 2, int(w[4])) for w in words
                  if w[4].isdigit() and w[2] < frame_left)
    rowh = rows[1][0] - rows[0][0]
    return {f"{c}-{r}": pymupdf.Rect(cx - colw / 2, ry - rowh / 2, cx + colw / 2, ry + rowh / 2)
            for cx, c in cols for ry, r in rows}


def name_rects(words, name: str) -> list["pymupdf.Rect"]:
    """Rects of `name` in a page's word list (consecutive words on one text line)."""
    toks = name.split()
    out = []
    for i, w in enumerate(words):
        if w[4] != toks[0]:
            continue
        seq = words[i:i + len(toks)]
        if len(seq) == len(toks) and all(x[4] == t for x, t in zip(seq, toks)) \
                and len({(x[5], x[6]) for x in seq}) == 1:
            out.append(pymupdf.Rect(seq[0][:4]) | pymupdf.Rect(seq[-1][:4]))
    return out


def test_every_index_entry_is_printed_in_its_cell(doc, q):
    """Every index name is printed inside (or within ~2 mm of) the cell the index gives.
    Cells are measured on the PDF itself, so this checks the rendered page, not the SQL."""
    rows = q("""SELECT name, state, page_no, cell_label FROM carto.place_index
                WHERE is_primary ORDER BY place_id""")
    cells, words = {}, {}
    wrong = []
    for name, st, page_no, cell in rows:
        page = doc[page_no - 1]
        t = CELL_TOLERANCE_PT
        if page_no not in cells:
            cells[page_no] = grid_cells(page)
        rect = cells[page_no][cell] + (-t, -t, t, t)
        if page_no not in words:
            words[page_no] = [w[:4] + (unicodedata.normalize("NFKC", w[4]),) + w[5:]
                              for w in page.get_text("words", flags=SEARCH_FLAGS)]
        hits = name_rects(words[page_no], name)
        if not any(h.intersects(rect) for h in hits):
            wrong.append((name, st, page_no, cell, [tuple(round(v) for v in h) for h in hits]))
    assert not wrong, f"label not in the indexed cell: {wrong}"


def test_file_size_is_reported(doc, record_property):
    mb = PDF.stat().st_size / 1e6
    record_property("pdf_mb", round(mb, 2))
    if mb > WARN_PDF_MB:
        import warnings
        warnings.warn(f"atlas.pdf is {mb:.1f} MB (> {WARN_PDF_MB} MB)")
