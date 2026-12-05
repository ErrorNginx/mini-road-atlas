"""Output tests on output/atlas.pdf (PRD §10.3). Skipped when the PDF has not been built.

Phase 3 basics: page count, page size/orientation, fonts, attribution, index vs map text.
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
