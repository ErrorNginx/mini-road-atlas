"""Load and validate config/regions.yaml.

Usage:
    python -m etl.py.config [path]      # validate and print a summary

Every problem found is reported at once, so a broken config is fixed in one go.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "config" / "regions.yaml"
ORIENTATIONS = ("portrait", "landscape")
MAX_PARTS = 4


class ConfigError(ValueError):
    """Raised with a list of human-readable problems."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("Invalid config:\n  - " + "\n  - ".join(problems))


@dataclass(frozen=True)
class Region:
    code: str
    fips: str
    name: str
    geofabrik: str
    enabled: bool
    orientation: str | None = None
    pages: int | None = None


@dataclass(frozen=True)
class Config:
    title: str
    crs: str
    tiger_year: int | None
    acs_year: int | None
    frame_in: dict[str, tuple[float, float]]
    nice_scales: tuple[int, ...]
    max_scale_denom: int
    landscape_ratio: float
    bbox_buffer: float
    split_overlap: float
    grid_cols: int
    filters: dict[str, float]
    rank_breaks: tuple[int, ...]
    max_rank_shown: int
    force_label_spacing_m: float
    regions: tuple[Region, ...] = field(default_factory=tuple)

    @property
    def srid(self) -> int:
        return int(self.crs.split(":")[1])

    @property
    def enabled_regions(self) -> tuple[Region, ...]:
        return tuple(r for r in self.regions if r.enabled)


def _num(problems: list[str], where: str, value: Any, *, kind=float, lo=None, hi=None,
         lo_open=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        problems.append(f"{where}: expected a number, got {value!r}")
        return None
    if kind is int and not float(value).is_integer():
        problems.append(f"{where}: expected an integer, got {value!r}")
        return None
    v = kind(value)
    if lo is not None and (v <= lo if lo_open else v < lo):
        problems.append(f"{where}: must be {'>' if lo_open else '>='} {lo}, got {v}")
    if hi is not None and v > hi:
        problems.append(f"{where}: must be <= {hi}, got {v}")
    return v


def _year(problems, where, value):
    if value is None:
        return None
    return _num(problems, where, value, kind=int, lo=2010, hi=2100)


def _require(problems: list[str], where: str, mapping: Any, keys: tuple[str, ...]) -> dict:
    if not isinstance(mapping, dict):
        problems.append(f"{where}: expected a mapping, got {type(mapping).__name__}")
        return {}
    for k in keys:
        if k not in mapping:
            problems.append(f"{where}.{k}: missing")
    return mapping


def parse(raw: Any) -> Config:
    p: list[str] = []
    root = _require(p, "<root>", raw, ("atlas", "pages", "filters", "places", "regions"))

    atlas = _require(p, "atlas", root.get("atlas", {}), ("title", "crs", "tiger_year", "acs_year"))
    title = atlas.get("title")
    if not isinstance(title, str) or not title.strip():
        p.append("atlas.title: must be a non-empty string")
    crs = atlas.get("crs")
    if not (isinstance(crs, str) and re.fullmatch(r"EPSG:\d{4,6}", crs)):
        p.append(f"atlas.crs: expected 'EPSG:<code>', got {crs!r}")
    else:
        try:
            from pyproj import CRS
            c = CRS.from_user_input(crs)
            unit = c.axis_info[0].unit_name if c.axis_info else ""
            if not c.is_projected or unit not in ("metre", "meter"):
                p.append(f"atlas.crs: {crs} must be a projected CRS in metres "
                         f"(got projected={c.is_projected}, unit={unit!r})")
        except ImportError:  # e.g. inside the qgis container: checked in the etl container
            pass
        except Exception as e:  # unknown code
            p.append(f"atlas.crs: {crs} is not a known CRS ({e})")
    tiger_year = _year(p, "atlas.tiger_year", atlas.get("tiger_year"))
    acs_year = _year(p, "atlas.acs_year", atlas.get("acs_year"))

    pages = _require(p, "pages", root.get("pages", {}), (
        "frame_in", "nice_scales", "max_scale_denom", "landscape_ratio",
        "bbox_buffer", "split_overlap", "grid_cols"))
    frame_in: dict[str, tuple[float, float]] = {}
    fi = pages.get("frame_in", {})
    if not isinstance(fi, dict):
        p.append("pages.frame_in: expected a mapping {portrait: [w, h], landscape: [w, h]}")
        fi = {}
    for o in ORIENTATIONS:
        wh = fi.get(o)
        if not (isinstance(wh, list) and len(wh) == 2):
            p.append(f"pages.frame_in.{o}: expected [width_in, height_in]")
            continue
        w = _num(p, f"pages.frame_in.{o}[0]", wh[0], lo=0, hi=11, lo_open=True)
        h = _num(p, f"pages.frame_in.{o}[1]", wh[1], lo=0, hi=11, lo_open=True)
        if w is not None and h is not None:
            frame_in[o] = (w, h)
    if "portrait" in frame_in and frame_in["portrait"][0] >= frame_in["portrait"][1]:
        p.append("pages.frame_in.portrait: width must be smaller than height")
    if "landscape" in frame_in and frame_in["landscape"][0] <= frame_in["landscape"][1]:
        p.append("pages.frame_in.landscape: width must be larger than height")

    scales_raw = pages.get("nice_scales", [])
    scales: list[int] = []
    if not isinstance(scales_raw, list) or not scales_raw:
        p.append("pages.nice_scales: expected a non-empty list of integers")
    else:
        for i, s in enumerate(scales_raw):
            v = _num(p, f"pages.nice_scales[{i}]", s, kind=int, lo=1000)
            if v is not None:
                scales.append(v)
        if scales != sorted(set(scales)):
            p.append("pages.nice_scales: must be strictly increasing without duplicates")
    max_scale = _num(p, "pages.max_scale_denom", pages.get("max_scale_denom"), kind=int, lo=1000)
    if scales and max_scale is not None and min(scales) > max_scale:
        p.append("pages.max_scale_denom: smaller than every value in nice_scales")
    ratio = _num(p, "pages.landscape_ratio", pages.get("landscape_ratio"), lo=0, lo_open=True)
    buffer = _num(p, "pages.bbox_buffer", pages.get("bbox_buffer"), lo=0, hi=0.5)
    overlap = _num(p, "pages.split_overlap", pages.get("split_overlap"), lo=0, hi=0.5)
    grid_cols = _num(p, "pages.grid_cols", pages.get("grid_cols"), kind=int, lo=1, hi=26)

    filters_raw = _require(p, "filters", root.get("filters", {}), (
        "poi_max_dist_m", "fuel_max_dist_m", "fuel_min_spacing_m",
        "water_min_area_m2", "overview_simplify_m", "display_simplify_m"))
    filters = {}
    for k, v in filters_raw.items():
        n = _num(p, f"filters.{k}", v, lo=0)
        if n is not None:
            filters[k] = n

    places = _require(p, "places", root.get("places", {}),
                      ("rank_breaks", "max_rank_shown", "force_label_spacing_m"))
    breaks_raw = places.get("rank_breaks", [])
    breaks: list[int] = []
    if not isinstance(breaks_raw, list) or not breaks_raw:
        p.append("places.rank_breaks: expected a non-empty list of populations")
    else:
        for i, b in enumerate(breaks_raw):
            v = _num(p, f"places.rank_breaks[{i}]", b, kind=int, lo=1)
            if v is not None:
                breaks.append(v)
        if breaks != sorted(set(breaks), reverse=True):
            p.append("places.rank_breaks: must be strictly decreasing")
    max_rank = _num(p, "places.max_rank_shown", places.get("max_rank_shown"), kind=int,
                    lo=1, hi=len(breaks) + 1 if breaks else 1)
    force_spacing = _num(p, "places.force_label_spacing_m", places.get("force_label_spacing_m"),
                         lo=0, hi=100000)

    regions: list[Region] = []
    regs = root.get("regions", [])
    if not isinstance(regs, list) or not regs:
        p.append("regions: expected a non-empty list")
        regs = []
    seen_codes: set[str] = set()
    seen_fips: set[str] = set()
    for i, r in enumerate(regs):
        w = f"regions[{i}]"
        r = _require(p, w, r, ("code", "fips", "name", "geofabrik", "enabled"))
        if not r:
            continue
        w = f"regions[{i}] ({r.get('code', '?')})"
        allowed = {"code", "fips", "name", "geofabrik", "enabled", "orientation", "pages"}
        for extra in sorted(set(r) - allowed):
            p.append(f"{w}.{extra}: unknown key (allowed: {', '.join(sorted(allowed))})")
        code, fips = r.get("code"), r.get("fips")
        if not (isinstance(code, str) and re.fullmatch(r"[A-Z]{2}", code)):
            p.append(f"{w}.code: expected a 2-letter uppercase USPS code, got {code!r}")
        elif code in seen_codes:
            p.append(f"{w}.code: duplicate {code}")
        else:
            seen_codes.add(code)
        if not (isinstance(fips, str) and re.fullmatch(r"\d{2}", fips)):
            p.append(f"{w}.fips: expected a quoted 2-digit string like \"09\", got {fips!r}")
        elif fips in seen_fips:
            p.append(f"{w}.fips: duplicate {fips}")
        else:
            seen_fips.add(fips)
        if not isinstance(r.get("name"), str) or not r.get("name"):
            p.append(f"{w}.name: must be a non-empty string")
        gf = r.get("geofabrik")
        if not (isinstance(gf, str) and re.fullmatch(r"[a-z]+(-[a-z]+)*", gf)):
            p.append(f"{w}.geofabrik: expected a slug like 'rhode-island', got {gf!r}")
        if not isinstance(r.get("enabled"), bool):
            p.append(f"{w}.enabled: expected true/false, got {r.get('enabled')!r}")
        orient = r.get("orientation")
        if orient is not None and orient not in ORIENTATIONS:
            p.append(f"{w}.orientation: expected portrait|landscape, got {orient!r}")
        n_pages = r.get("pages")
        if n_pages is not None:
            n_pages = _num(p, f"{w}.pages", n_pages, kind=int, lo=1, hi=MAX_PARTS)
        regions.append(Region(
            code=code, fips=fips, name=r.get("name"), geofabrik=gf,
            enabled=r.get("enabled") is True, orientation=orient, pages=n_pages))
    if regions and not any(r.enabled for r in regions):
        p.append("regions: no region has enabled: true")

    if p:
        raise ConfigError(p)
    return Config(
        title=title, crs=crs, tiger_year=tiger_year, acs_year=acs_year,
        frame_in=frame_in, nice_scales=tuple(scales), max_scale_denom=max_scale,
        landscape_ratio=ratio, bbox_buffer=buffer, split_overlap=overlap,
        grid_cols=grid_cols, filters=filters, rank_breaks=tuple(breaks),
        max_rank_shown=max_rank, force_label_spacing_m=force_spacing, regions=tuple(regions))


def load(path: str | Path = DEFAULT_PATH) -> Config:
    path = Path(path)
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError([f"{path}: file not found"]) from None
    except yaml.YAMLError as e:
        raise ConfigError([f"{path}: YAML syntax error: {e}"]) from None
    return parse(raw)


def main(argv: list[str]) -> int:
    # Shell helpers for etl/load.sh:
    #   --regions  -> "CODE FIPS GEOFABRIK" per enabled region
    #   --get KEY  -> one scalar (tiger_year, acs_year)
    if len(argv) > 1 and argv[1] == "--regions":
        for r in load().enabled_regions:
            print(r.code, r.fips, r.geofabrik)
        return 0
    if len(argv) > 2 and argv[1] == "--get":
        print(getattr(load(), argv[2]))
        return 0
    path = Path(argv[1]) if len(argv) > 1 else DEFAULT_PATH
    try:
        cfg = load(path)
    except ConfigError as e:
        print(e, file=sys.stderr)
        return 1
    enabled = ", ".join(r.code for r in cfg.enabled_regions)
    print(f"OK {path}: {len(cfg.regions)} regions, enabled: {enabled}; "
          f"tiger_year={cfg.tiger_year} acs_year={cfg.acs_year}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
