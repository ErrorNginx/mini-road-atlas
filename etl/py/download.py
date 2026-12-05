"""01_download: fetch raw inputs for every enabled region into data/raw/.

Idempotent: a file is skipped when it exists locally, its sha256 equals the one in
data/raw/manifest.json and the remote still reports the same version (Last-Modified /
size for static files, resolved dated URL for Geofabrik). API responses (ACS, byways)
are always fetched, but only rewritten when their sha256 changes.

Usage: python -m etl.py.download
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import pyogrio
import requests

from etl.py import config as cfgmod

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MANIFEST = RAW / "manifest.json"
CENSUS = "https://www2.census.gov/geo/tiger"
GEOFABRIK = "https://download.geofabrik.de/north-america/us"
# Natural Earth admin-0 countries v5.1.1 (public domain): land outside the US (Canada) as
# grey context. Official CDN; the link on naturalearthdata.com returned HTTP 500 on
# 2026-12-05 (docs/VERIFICATION.md §14).
NE_COUNTRIES = "https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip"
ACS_API = "https://api.census.gov/data/{year}/acs/acs5"
BYWAYS = ("https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/"
          "FHWA_ScenicByways_08042026_gdb/FeatureServer/0/query")
UA = {"User-Agent": "mini-road-atlas/0.1 (portfolio demo pipeline)"}

session = requests.Session()
session.headers.update(UA)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return {"files": {}}


def save_manifest(m: dict) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(m, indent=2, sort_keys=True) + "\n")
    tmp.replace(MANIFEST)


def _get(url: str, **kw) -> requests.Response:
    for attempt in range(4):
        try:
            r = session.get(url, timeout=120, **kw)
            if r.status_code < 500:
                return r
        except requests.RequestException as e:
            if attempt == 3:
                raise
            print(f"  retry {url}: {e}")
        time.sleep(2 ** attempt)
    r.raise_for_status()
    return r


def _head(url: str) -> requests.Response:
    r = session.head(url, timeout=60, allow_redirects=True)
    r.raise_for_status()
    return r


def _record(m: dict, rel: str, path: Path, **meta) -> None:
    m["files"][rel] = {
        **meta,
        "size": path.stat().st_size,
        "sha256": sha256_file(path),
        "downloaded_at": now(),
    }
    save_manifest(m)


def _stream_to(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
        with session.get(url, stream=True, timeout=300) as r:
            r.raise_for_status()
            for chunk in r.iter_content(1 << 20):
                tmp.write(chunk)
    Path(tmp.name).replace(dest)


def fetch_static(m: dict, url: str, rel: str, stats: dict) -> Path:
    """Static file (Census): skip when sha and remote version are unchanged."""
    dest = RAW / rel
    head = _head(url)
    version = {"last_modified": head.headers.get("Last-Modified"),
               "content_length": head.headers.get("Content-Length")}
    old = m["files"].get(rel)
    if (old and dest.exists() and old.get("sha256") == sha256_file(dest)
            and old.get("last_modified") == version["last_modified"]
            and old.get("content_length") == version["content_length"]):
        stats["skipped"] += 1
        print(f"  skip  {rel}")
        return dest
    _stream_to(url, dest)
    _record(m, rel, dest, url=url, resolved_url=head.url, **version)
    stats["downloaded"] += 1
    print(f"  got   {rel} ({dest.stat().st_size / 1e6:.1f} MB)")
    return dest


def fetch_geofabrik(m: dict, slug: str, rel: str, stats: dict) -> Path:
    """Geofabrik '-latest' redirects to a dated snapshot; record and verify md5."""
    url = f"{GEOFABRIK}/{slug}/{slug}-latest.osm.pbf"
    dest = RAW / rel
    head = _head(url)
    resolved = head.url
    old = m["files"].get(rel)
    if (old and dest.exists() and old.get("resolved_url") == resolved
            and old.get("sha256") == sha256_file(dest)):
        stats["skipped"] += 1
        print(f"  skip  {rel} ({resolved.rsplit('/', 1)[-1]})")
        return dest
    _stream_to(resolved, dest)
    md5_expected = None
    md5r = _get(url + ".md5")
    if md5r.status_code == 200:
        md5_expected = md5r.text.split()[0]
        h = hashlib.md5()
        with dest.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != md5_expected:
            # the md5 of '-latest' can lag a fresh snapshot by minutes; warn, do not fail
            print(f"  WARN md5 mismatch for {rel} (latest.md5 may belong to another snapshot)")
    _record(m, rel, dest, url=url, resolved_url=resolved,
            last_modified=head.headers.get("Last-Modified"), md5_published=md5_expected)
    stats["downloaded"] += 1
    print(f"  got   {rel} ({dest.stat().st_size / 1e6:.1f} MB, {resolved.rsplit('/', 1)[-1]})")
    return dest


def fetch_api(m: dict, url: str, params: dict, rel: str, stats: dict,
              transform=None, secret_params=()) -> Path:
    """API response: always fetched, rewritten only when content changes.
    secret_params are sent but never written to the manifest."""
    dest = RAW / rel
    r = _get(url, params=params, allow_redirects=False)
    if r.status_code in (301, 302) and "key" in (r.headers.get("Location") or ""):
        raise SystemExit(f"Census API rejected the key ({r.headers['Location']}). "
                         "Check CENSUS_API_KEY in .env.")
    r.raise_for_status()
    body = transform(r) if transform else r.content
    new_sha = hashlib.sha256(body).hexdigest()
    public = {k: v for k, v in params.items() if k not in secret_params}
    shown_url = f"{url}?{urlencode(public)}"
    old = m["files"].get(rel)
    if old and dest.exists() and old.get("sha256") == new_sha == sha256_file(dest):
        stats["skipped"] += 1
        print(f"  same  {rel}")
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(body)
    _record(m, rel, dest, url=shown_url)
    stats["downloaded"] += 1
    print(f"  got   {rel}")
    return dest


def acs_csv(r: requests.Response) -> bytes:
    rows = r.json()
    header, data = rows[0], rows[1:]
    out = [",".join(header)]
    for row in sorted(data, key=lambda x: x[2:]):
        out.append(",".join('"' + str(v).replace('"', '""') + '"' for v in row))
    return ("\n".join(out) + "\n").encode()


def county_fips(cb_county_zip: Path, state_fips: str) -> list[str]:
    layer = cb_county_zip.stem
    df = pyogrio.read_dataframe(f"/vsizip/{cb_county_zip}/{layer}.shp", read_geometry=False,
                                columns=["STATEFP", "COUNTYFP"],
                                where=f"STATEFP = '{state_fips}'")
    return sorted(df["COUNTYFP"].tolist())


def main() -> int:
    cfg = cfgmod.load()
    y, acs_year = cfg.tiger_year, cfg.acs_year
    if not y or not acs_year:
        raise SystemExit("config: atlas.tiger_year and atlas.acs_year must be set")
    key = os.environ.get("CENSUS_API_KEY", "").strip()
    if not key:
        raise SystemExit("CENSUS_API_KEY is empty: set it in .env")
    m = load_manifest()
    m["tiger_year"], m["acs_year"] = y, acs_year
    stats = {"downloaded": 0, "skipped": 0}
    t0 = time.time()

    print("Cartographic Boundary (national):")
    fetch_static(m, f"{CENSUS}/GENZ{y}/shp/cb_{y}_us_state_500k.zip",
                 f"cb/us/cb_{y}_us_state_500k.zip", stats)
    cb_county = fetch_static(m, f"{CENSUS}/GENZ{y}/shp/cb_{y}_us_county_500k.zip",
                             f"cb/us/cb_{y}_us_county_500k.zip", stats)
    print("Natural Earth countries (national):")
    fetch_static(m, NE_COUNTRIES, "ne/ne_10m_admin_0_countries.zip", stats)

    for reg in cfg.enabled_regions:
        s, st = reg.fips, reg.code
        print(f"{st} ({reg.name}):")
        for kind in ("prisecroads", "cousub", "place"):
            fetch_static(m, f"{CENSUS}/TIGER{y}/{kind.upper()}/tl_{y}_{s}_{kind}.zip",
                         f"tiger/{kind}/{st}/tl_{y}_{s}_{kind}.zip", stats)
        for c in county_fips(cb_county, s):
            fetch_static(m, f"{CENSUS}/TIGER{y}/AREAWATER/tl_{y}_{s}{c}_areawater.zip",
                         f"tiger/areawater/{st}/tl_{y}_{s}{c}_areawater.zip", stats)
            # All names of every road edge (route numbers hidden behind local names)
            fetch_static(m, f"{CENSUS}/TIGER{y}/FEATNAMES/tl_{y}_{s}{c}_featnames.zip",
                         f"tiger/featnames/{st}/tl_{y}_{s}{c}_featnames.zip", stats)
        fetch_geofabrik(m, reg.geofabrik, f"osm/{st}/{reg.geofabrik}-latest.osm.pbf", stats)
        for geo, tag in (("county subdivision:*", "cousub"), ("place:*", "place")):
            fetch_api(m, ACS_API.format(year=acs_year),
                      {"get": "NAME,B01003_001E", "for": geo, "in": f"state:{s}", "key": key},
                      f"acs/{st}/acs5_{acs_year}_{tag}.csv", stats,
                      transform=acs_csv, secret_params=("key",))
        fetch_api(m, BYWAYS,
                  {"where": f"STATE = '{st}'", "outFields": "*", "outSR": "4326",
                   "f": "geojson", "orderByFields": "OBJECTID"},
                  f"byways/{st}/byways.geojson", stats)

    m["last_run"] = {"finished_at": now(), "seconds": round(time.time() - t0, 1), **stats}
    save_manifest(m)
    print(f"done: {stats['downloaded']} downloaded, {stats['skipped']} unchanged, "
          f"{time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
