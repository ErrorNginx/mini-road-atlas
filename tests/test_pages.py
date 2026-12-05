"""Unit tests for the page algorithm (etl/py/pages.py). No database needed."""
import copy

import pytest
import yaml

from etl.py import config as cfgmod
from etl.py import pages as P

BASE = yaml.safe_load(cfgmod.DEFAULT_PATH.read_text())
CFG = cfgmod.parse(BASE)
KM = 1000.0


def box(w_km, h_km, x0=0.0, y0=0.0):
    return P.BBox(x0, y0, x0 + w_km * KM, y0 + h_km * KM)


def cfg_with(**region_overrides):
    d = copy.deepcopy(BASE)
    d["regions"][0].update(region_overrides)
    return cfgmod.parse(d)


def test_small_bbox_gives_one_portrait_page_at_largest_scale():
    pages = P.plan_state("RI", "Rhode Island", box(30, 40), CFG)
    assert len(pages) == 1
    p = pages[0]
    assert p.orientation == "portrait"
    assert p.scale_denom == min(CFG.nice_scales)
    assert p.title == "Rhode Island"


def test_footprint_matches_frame_times_scale_and_covers_bbox():
    b = box(60, 90)
    (p,) = P.plan_state("RI", "Rhode Island", b, CFG)
    w_in, h_in = CFG.frame_in[p.orientation]
    assert p.footprint.width == pytest.approx(w_in * 0.0254 * p.scale_denom)
    assert p.footprint.height == pytest.approx(h_in * 0.0254 * p.scale_denom)
    assert p.footprint.xmin <= b.xmin and p.footprint.xmax >= b.xmax
    assert p.footprint.ymin <= b.ymin and p.footprint.ymax >= b.ymax


def test_wide_bbox_gives_landscape():
    (p,) = P.plan_state("CT", "Connecticut", box(150, 90), CFG)
    assert p.orientation == "landscape"


def test_ratio_just_below_threshold_stays_portrait():
    # buffer is proportional, so the ratio of the buffered box equals the raw ratio
    (p,) = P.plan_state("XX", "X", box(114, 100), CFG)
    assert p.orientation == "portrait"


def test_too_large_bbox_splits_in_two_with_overlap():
    # 330 x 110 km after buffering: no single frame at <= 1:750k, two landscape halves do
    b = box(300, 100)
    pages = P.plan_state("MA", "Massachusetts", b, CFG)
    assert len(pages) == 2
    assert [p.title for p in pages] == ["Massachusetts — West", "Massachusetts — East"]
    assert all(p.scale_denom <= CFG.max_scale_denom for p in pages)
    west, east = pages
    assert west.footprint.xmax > east.footprint.xmin, "parts must overlap"
    # together the two frames cover the whole buffered box
    bb = b.buffered(CFG.bbox_buffer)
    assert west.footprint.xmin <= bb.xmin and east.footprint.xmax >= bb.xmax


def test_split_box_overlap_amount():
    parts = P.split_box(box(100, 10), 2, 0.05)
    overlap = parts[0].xmax - parts[1].xmin
    assert overlap == pytest.approx(0.05 * 100 * KM)


def test_tall_split_orders_north_first():
    parts = P.split_box(box(10, 100), 2, 0.05)
    assert parts[0].ymax > parts[1].ymax


def test_pages_override_is_respected():
    cfg = cfg_with(pages=2)
    pages = P.plan_state("RI", "Rhode Island", box(30, 40), cfg, pages=2)
    assert len(pages) == 2


def test_pages_override_too_small_raises():
    with pytest.raises(ValueError, match="too few"):
        P.plan_state("MA", "Massachusetts", box(400, 140), CFG, pages=1)


def test_split_recurses_when_halves_still_do_not_fit():
    # wide AND tall (like MA with Nantucket): halves are split again north/south
    pages = P.plan_state("MA", "Massachusetts", box(300, 183), CFG)
    assert len(pages) == 4
    assert pages[0].title == "Massachusetts — Northwest"
    assert all(p.scale_denom <= CFG.max_scale_denom for p in pages)


def test_split_halves_shrink_to_the_land_they_contain():
    # MA-like: 340 km wide; the west half has land only in a 85 km band, the east
    # half spans the full 183 km. Without shrink -> 4 pages (one mostly empty).
    land = [box(160, 85, 0, 90 * KM), box(150, 183, 190 * KM)]  # offsets in metres; gap > overlap

    def shrink(b):
        parts = [P.BBox(max(l.xmin, b.xmin), max(l.ymin, b.ymin), min(l.xmax, b.xmax),
                        min(l.ymax, b.ymax)) for l in land]
        parts = [q for q in parts if q.xmin < q.xmax and q.ymin < q.ymax]
        if not parts:
            return None
        return P.BBox(min(q.xmin for q in parts), min(q.ymin for q in parts),
                      max(q.xmax for q in parts), max(q.ymax for q in parts))

    assert len(P.plan_state("MA", "Massachusetts", box(340, 183), CFG)) == 4
    pages = P.plan_state("MA", "Massachusetts", box(340, 183), CFG, shrink=shrink)
    assert [p.title for p in pages] == ["Massachusetts — West", "Massachusetts — Northeast",
                                        "Massachusetts — Southeast"]
    west = pages[0].footprint
    assert west.ymin < 90 * KM and west.ymax > 175 * KM  # centred on the land band
    assert all(p.scale_denom <= CFG.max_scale_denom for p in pages)


def test_orientation_override_is_respected():
    (p,) = P.plan_state("CT", "Connecticut", box(100, 60), CFG, orientation="portrait")
    assert p.orientation == "portrait"


def test_plan_atlas_numbers_pages_in_config_order():
    d = copy.deepcopy(BASE)
    for r in d["regions"]:  # independent of which regions the repo config enables
        r["enabled"] = r["code"] in ("RI", "CT", "MA")
    cfg = cfgmod.parse(d)
    bbs = {"RI": box(70, 100), "CT": box(170, 100, x0=-200_000),
           "MA": box(300, 100, y0=80_000)}
    pages = P.plan_atlas(bbs, cfg)
    assert pages[0].kind == "overview" and pages[0].page_no == 2
    assert [p.page_no for p in pages] == list(range(2, 2 + len(pages)))
    assert [p.state for p in pages[1:]][0] == "RI"
    states_in_order = [p.state for p in pages[1:]]
    assert states_in_order.index("CT") < states_in_order.index("MA")


def test_grid_rows_make_near_square_cells():
    for o, frame in CFG.frame_in.items():
        rows = P.grid_rows_for(frame, CFG.grid_cols)
        cell_w, cell_h = frame[0] / CFG.grid_cols, frame[1] / rows
        assert 0.75 < cell_w / cell_h < 1.33, o
