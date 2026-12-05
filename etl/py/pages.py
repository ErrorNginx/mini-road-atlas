"""Atlas page plan (PRD §8.3): bbox + config -> list of pages, then carto.atlas_pages.

The planning functions are pure (no database) so they can be unit-tested.
`python -m etl.py.pages` reads state geometries from carto.boundaries and writes
carto.atlas_pages, the single source of truth for map frames, grid and index.

Page numbering: 1 = cover, 2 = overview, state pages from 3 in config order.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, replace
from typing import Callable

from etl.py import config as cfgmod

M_PER_IN = 0.0254
COVER_PAGE, OVERVIEW_PAGE, FIRST_STATE_PAGE = 1, 2, 3
# Overview may be smaller in scale than state pages; candidates beyond nice_scales.
OVERVIEW_EXTRA_SCALES = (1_000_000, 1_250_000, 1_500_000, 2_000_000, 2_500_000,
                         3_000_000, 4_000_000, 5_000_000, 7_500_000, 10_000_000)


@dataclass(frozen=True)
class BBox:
    xmin: float
    ymin: float
    xmax: float
    ymax: float

    @property
    def width(self) -> float:
        return self.xmax - self.xmin

    @property
    def height(self) -> float:
        return self.ymax - self.ymin

    @property
    def center(self) -> tuple[float, float]:
        return ((self.xmin + self.xmax) / 2, (self.ymin + self.ymax) / 2)

    def buffered(self, frac: float) -> "BBox":
        dx, dy = self.width * frac, self.height * frac
        return BBox(self.xmin - dx, self.ymin - dy, self.xmax + dx, self.ymax + dy)


@dataclass(frozen=True)
class Page:
    kind: str                 # 'overview' | 'state'
    state: str | None
    part: int
    parts: int
    title: str
    orientation: str          # 'portrait' | 'landscape'
    scale_denom: int
    footprint: BBox           # exactly what the map frame shows
    grid_cols: int
    grid_rows: int
    page_no: int = 0


def frame_ground_m(frame_in: tuple[float, float], scale: int) -> tuple[float, float]:
    """Ground size (m) covered by a frame of frame_in inches at 1:scale."""
    return frame_in[0] * M_PER_IN * scale, frame_in[1] * M_PER_IN * scale


def choose_orientation(box: BBox, landscape_ratio: float) -> str:
    return "landscape" if box.width / box.height > landscape_ratio else "portrait"


def smallest_fitting_scale(box: BBox, frame_in: tuple[float, float],
                           scales: tuple[int, ...]) -> int | None:
    """Largest map scale (= smallest denominator) whose frame covers the box."""
    for s in sorted(scales):
        w, h = frame_ground_m(frame_in, s)
        if box.width <= w and box.height <= h:
            return s
    return None


def grid_rows_for(frame_in: tuple[float, float], cols: int) -> int:
    """Rows so that cells are as close to square as possible."""
    return max(1, round(cols * frame_in[1] / frame_in[0]))


def footprint_for(box: BBox, frame_in: tuple[float, float], scale: int) -> BBox:
    w, h = frame_ground_m(frame_in, scale)
    cx, cy = box.center
    return BBox(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def split_box(box: BBox, n: int, overlap: float) -> list[BBox]:
    """Split along the longest axis into n parts; neighbours overlap by
    `overlap` x total length. Parts are ordered west->east or north->south."""
    horizontal = box.width >= box.height
    length = box.width if horizontal else box.height
    step = length / n
    pad = overlap * length / 2
    parts = []
    for i in range(n):
        lo = max(0.0, i * step - (pad if i > 0 else 0))
        hi = min(length, (i + 1) * step + (pad if i < n - 1 else 0))
        if horizontal:
            parts.append(BBox(box.xmin + lo, box.ymin, box.xmin + hi, box.ymax))
        else:  # north first
            parts.append(BBox(box.xmin, box.ymax - hi, box.xmax, box.ymax - lo))
    return parts


def _direction_title(name: str, path: list[str]) -> str:
    """path like ['West', 'North'] -> 'Name — Northwest'."""
    if not path:
        return name
    ns = [d for d in path if d in ("North", "South", "Central N", "Central S")]
    we = [d for d in path if d in ("West", "East")]
    if len(ns) == 1 and len(we) == 1 and len(path) == 2:
        return f"{name} — {ns[0]}{we[0].lower()}"
    return f"{name} — {' '.join(path)}"


def _fit(box: BBox, cfg: cfgmod.Config, orientation: str | None,
         limit: int) -> tuple[str, int] | None:
    o = orientation or choose_orientation(box, cfg.landscape_ratio)
    scales = tuple(s for s in cfg.nice_scales if s <= limit)
    s = smallest_fitting_scale(box, cfg.frame_in[o], scales)
    return (o, s) if s else None


Shrink = Callable[[BBox], "BBox | None"]


def _split_recursive(box: BBox, cfg: cfgmod.Config, orientation: str | None, limit: int,
                     path: list[str], depth: int = 0,
                     shrink: Shrink | None = None) -> list[tuple[BBox, str, int, list[str]]]:
    """PRD §8.3 step 4: if a box does not fit at <= max scale, halve it along its
    longest axis (with overlap) and repeat for each half.

    shrink(half) returns the (unbuffered) extent of the state inside that half, so a
    half is fitted around the land it really contains (e.g. western MA is ~85 km tall,
    although the whole state, with Nantucket, is 182 km). None = keep the half as is."""
    fit = _fit(box, cfg, orientation, limit)
    if fit:
        return [(box, fit[0], fit[1], path)]
    if depth >= 3:  # 8 parts per state is far beyond this project's scope
        raise ValueError(f"does not fit in 8 parts at 1:{limit:,}")
    horizontal = box.width >= box.height
    names = ("West", "East") if horizontal else ("North", "South")
    out = []
    for half, word in zip(split_box(box, 2, cfg.split_overlap), names):
        if shrink is not None:
            inner = shrink(half)
            if inner is None:  # no land of the state in this half: no page
                continue
            half = inner.buffered(cfg.bbox_buffer)
        out += _split_recursive(half, cfg, orientation, limit, path + [word], depth + 1, shrink)
    return out


def plan_state(code: str, name: str, bbox: BBox, cfg: cfgmod.Config,
               orientation: str | None = None, pages: int | None = None,
               shrink: Shrink | None = None) -> list[Page]:
    """Pages for one state. bbox = state extent in atlas.crs metres (unbuffered)."""
    box = bbox.buffered(cfg.bbox_buffer)
    limit = cfg.max_scale_denom

    if pages:  # owner override: exactly N parts along the longest axis
        parts = split_box(box, pages, cfg.split_overlap) if pages > 1 else [box]
        fits = [_fit(p, cfg, orientation, limit) for p in parts]
        if not all(fits):
            raise ValueError(f"{code}: pages: {pages} is too few to stay at or below "
                             f"1:{limit:,}; increase pages or remove the override")
        if pages == 2:
            words = ("West", "East") if box.width >= box.height else ("North", "South")
            titles = [_direction_title(name, [w]) for w in words]
        elif pages > 2:
            titles = [f"{name} — Part {i + 1} of {pages}" for i in range(pages)]
        else:
            titles = [name]
        plan = [(p, f[0], f[1], t) for p, f, t in zip(parts, fits, titles)]
    else:
        try:
            plan = [(p, o, s, _direction_title(name, path))
                    for p, o, s, path in _split_recursive(box, cfg, orientation, limit, [],
                                                          shrink=shrink)]
        except ValueError as e:
            raise ValueError(f"{code}: {e}") from None

    return [Page(kind="state", state=code, part=i + 1, parts=len(plan), title=title,
                 orientation=o, scale_denom=s, footprint=footprint_for(part, cfg.frame_in[o], s),
                 grid_cols=cfg.grid_cols, grid_rows=grid_rows_for(cfg.frame_in[o], cfg.grid_cols))
            for i, (part, o, s, title) in enumerate(plan)]


def plan_overview(bbox: BBox, cfg: cfgmod.Config, title: str) -> Page:
    box = bbox.buffered(cfg.bbox_buffer)
    o = choose_orientation(box, cfg.landscape_ratio)
    scales = tuple(sorted(set(cfg.nice_scales) | set(OVERVIEW_EXTRA_SCALES)))
    s = smallest_fitting_scale(box, cfg.frame_in[o], scales)
    if s is None:
        raise ValueError("overview: region too large for the largest overview scale")
    return Page(kind="overview", state=None, part=1, parts=1, title=title, orientation=o,
                scale_denom=s, footprint=footprint_for(box, cfg.frame_in[o], s),
                grid_cols=cfg.grid_cols, grid_rows=grid_rows_for(cfg.frame_in[o], cfg.grid_cols))


def plan_atlas(state_bboxes: dict[str, BBox], cfg: cfgmod.Config,
               shrinkers: dict[str, Shrink] | None = None) -> list[Page]:
    """All pages with final page numbers. state_bboxes keyed by region code;
    shrinkers (optional, per region code) see _split_recursive."""
    enabled = [r for r in cfg.enabled_regions if r.code in state_bboxes]
    missing = [r.code for r in cfg.enabled_regions if r.code not in state_bboxes]
    if missing:
        raise ValueError(f"no boundary geometry for enabled region(s): {', '.join(missing)}")
    union = BBox(min(b.xmin for b in state_bboxes.values()), min(b.ymin for b in state_bboxes.values()),
                 max(b.xmax for b in state_bboxes.values()), max(b.ymax for b in state_bboxes.values()))
    pages = [replace(plan_overview(union, cfg, "Overview"), page_no=OVERVIEW_PAGE)]
    no = FIRST_STATE_PAGE
    for r in enabled:
        for p in plan_state(r.code, r.name, state_bboxes[r.code], cfg, r.orientation, r.pages,
                            (shrinkers or {}).get(r.code)):
            pages.append(replace(p, page_no=no))
            no += 1
    return pages


# ------------------------------------------------------------------ database
def write_pages(pages: list[Page], srid: int) -> None:
    import psycopg

    with psycopg.connect() as con, con.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS carto.atlas_pages")
        cur.execute("""
            CREATE TABLE carto.atlas_pages (
              page_no     int PRIMARY KEY,
              kind        text NOT NULL CHECK (kind IN ('overview', 'state')),
              state       text,
              part        smallint NOT NULL,
              parts       smallint NOT NULL,
              title       text NOT NULL,
              orientation text NOT NULL CHECK (orientation IN ('portrait', 'landscape')),
              scale_denom int NOT NULL,
              grid_cols   smallint NOT NULL,
              grid_rows   smallint NOT NULL,
              width_km    numeric(8,1) NOT NULL,
              height_km   numeric(8,1) NOT NULL,
              footprint   geometry(Polygon, %s) NOT NULL)""" % int(srid))
        for p in pages:
            f = p.footprint
            cur.execute("""
                INSERT INTO carto.atlas_pages VALUES
                (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, ST_MakeEnvelope(%s,%s,%s,%s,%s))""",
                (p.page_no, p.kind, p.state, p.part, p.parts, p.title, p.orientation,
                 p.scale_denom, p.grid_cols, p.grid_rows, round(f.width / 1000, 1),
                 round(f.height / 1000, 1), f.xmin, f.ymin, f.xmax, f.ymax, srid))
        cur.execute("CREATE INDEX atlas_pages_footprint_gix ON carto.atlas_pages USING gist (footprint)")


def state_bboxes_from_db() -> dict[str, BBox]:
    import psycopg

    with psycopg.connect() as con, con.cursor() as cur:
        cur.execute("""SELECT state, ST_XMin(e), ST_YMin(e), ST_XMax(e), ST_YMax(e)
                       FROM (SELECT state, ST_Extent(geom)::box2d e FROM carto.boundaries
                             WHERE kind = 'state' AND is_atlas_state GROUP BY state) x""")
        return {r[0]: BBox(*r[1:]) for r in cur.fetchall()}


def state_shrinkers_from_db(con, codes, srid: int) -> dict[str, Shrink]:
    """Per state: box -> extent of the state's land inside that box (None if empty)."""
    def make(code: str) -> Shrink:
        def shrink(b: BBox) -> BBox | None:
            with con.cursor() as cur:
                cur.execute("""SELECT ST_XMin(e), ST_YMin(e), ST_XMax(e), ST_YMax(e) FROM (
                                 SELECT ST_Extent(ST_Intersection(geom,
                                          ST_MakeEnvelope(%s, %s, %s, %s, %s)))::box2d e
                                 FROM carto.boundaries
                                 WHERE kind = 'state' AND is_atlas_state AND state = %s) x""",
                            (b.xmin, b.ymin, b.xmax, b.ymax, srid, code))
                row = cur.fetchone()
            return BBox(*row) if row and row[0] is not None else None
        return shrink
    return {c: make(c) for c in codes}


def main() -> int:
    import psycopg

    cfg = cfgmod.load()
    bboxes = state_bboxes_from_db()
    with psycopg.connect() as con:
        pages = plan_atlas(bboxes, cfg, state_shrinkers_from_db(con, bboxes, cfg.srid))
    write_pages(pages, cfg.srid)
    for p in pages:
        f = p.footprint
        print(f"  p{p.page_no:>3} {p.kind:8} {p.title:32} {p.orientation:9} 1:{p.scale_denom:>9,} "
              f"{f.width / 1000:6.1f} x {f.height / 1000:6.1f} km  grid {p.grid_cols}x{p.grid_rows}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
