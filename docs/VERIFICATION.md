# Verification log

Everything below was checked on **2026-12-05** from the machine that builds this
project, mostly by querying the source directly (HTTP listings, Docker Hub and
GHCR registry APIs, ArcGIS REST, `ogrinfo` reading remote zip headers through
`/vsizip/vsicurl/` without downloading the full files).

Labels: **[checked: source]** = verified against the named source on the date above.
**[assumption]** = not verified yet; must be verified when first used.
**[decision pending]** = needs the project owner's approval.

---

## 1. QGIS version (PRD K3, K4) — decided: 4.4.0

| Item | Finding | Source |
|---|---|---|
| Current releases | **LTR 3.44.16** and **Latest 4.4.0** ("Currently available binaries: LTR 3.44.16 and Latest 4.4.0") | [checked: https://qgis.org/resources/roadmap/] |
| version.txt | "The current released version of QGIS is 4.4.0" | [checked: https://version.qgis.org/version.txt] |
| Which 4.x is LTR | Release schedule row `LTR/PR · 4.4.0 · 3.44.16 · 2026-11-20` → **4.4 is the first 4.x LTR**, not 4.2. Per QGIS policy a new LTR is also the Latest for its first four months and only replaces the previous LTR in the LTR repository when the next release (4.6.0, scheduled 2027-03-26) ships. | [checked: roadmap page, "Schedule" and "Release schedule" sections] |
| 4.2 status | 4.2.3 (2026-09-25) was the last 4.2 point release; no 4.2.4 is scheduled → 4.2 is end-of-life. | [checked: roadmap schedule] |
| Next point releases | 4.4.1 + 3.44.17 on 2026-12-18; 4.4.2 + 3.44.18 on 2027-01-15. | [checked: roadmap schedule] |
| Docker `qgis/qgis` tags | `4.4.0`, `4.4.0-resolute`, `4.4.0-trixie`, `stable` (= 4.4.0); `3.44.16`, `3.44.16-resolute`/`-noble`/`-trixie`/`-jammy`, `ltr` (= 3.44.16); `4.2.3`, `4.2.3-resolute` still listed. Digests: `4.4.0-resolute` = `sha256:193cda86…cc514` (1.06 GB amd64); `3.44.16-resolute` = `sha256:fa5380b2…cecf6` (0.85 GB); `4.2.3-resolute` = `sha256:5aae850e…9b839`. | [checked: Docker Hub API `hub.docker.com/v2/repositories/qgis/qgis/tags`] |
| Ubuntu 26.04 (resolute) packages | Repo `https://qgis.org/ubuntu` (Latest): `qgis 1:4.4.0+44resolute` (also keeps 4.2.x, 4.0.3). Repo `https://qgis.org/ubuntu-ltr`: `qgis 1:3.44.16+44resolute` (also 3.44.9–3.44.15). Older versions stay in the repo, so an exact version can be pinned with apt. | [checked: `dists/resolute/main/binary-amd64/Packages.gz` of both repos] |
| Install method | Official quickstart: install key to `/etc/apt/keyrings/qgis-archive-keyring.gpg` from `https://download.qgis.org/downloads/qgis-archive-keyring.gpg`, then a deb822 file `/etc/apt/sources.list.d/qgis.sources` with `URIs: https://qgis.org/debian` ("ubuntu" is a symlink to it), `Suites: resolute`, `Components: main`; LTR uses `https://qgis.org/debian-ltr`. Packages: `qgis`, `python3-qgis`, `qgis-plugin-grass`. Exact version pinned with an apt preferences file (all `*qgis*` packages, version `1:4.4.0+44resolute`). Steps in `docs/HOST_SETUP.md`. | [checked: https://qgis.org/resources/installation-guide/ (Debian/Ubuntu quickstart) + package list of resolute] |

### Recommendation: **QGIS 4.4.x (LTR) — `qgis/qgis:4.4.0-resolute` + apt `qgis=1:4.4.0+44resolute`**

Why (PRD K4 asked for "4.2.x, or 3.44.x as fallback"):
1. **4.2 is already end-of-life** and was never an LTR. The PRD's "4.2 planned as first 4.x LTR" was wrong; it is 4.4.
2. 4.4 is the LTR that will still be supported for the life of this portfolio piece. 3.44 leaves the LTR repo around 2027-03-26.
3. Same Ubuntu base (resolute) for the Docker image and the host means the same Qt6 / GDAL / PROJ family, which is what makes native and Docker renders match.
4. Learning on 4.x means menus and PyQGIS (Qt6) match current documentation.

Risks: 4.4.0 is a `.0` release (released 2026-11-20). Mitigation: pin exactly 4.4.0 on both sides now; bump both to 4.4.1 together after 2026-12-18 if a fix matters (`make versions` enforces equality). The Docker image is ~200 MB larger than 3.44.

Fallback: 3.44.16 (`qgis/qgis:3.44.16-resolute` + `ubuntu-ltr` repo) if 4.4.0 shows a blocking bug.

**Status: approved by the owner on 2026-12-05 and pinned.** Docker: `qgis/qgis:4.4.0-resolute@sha256:193cda86c4eb89d39c3dc7adcdeb60500908eb9baa87b3939e20ed04707cc514` (PyQGIS reports `4.4.0-Auckland`). Host: apt pin `1:4.4.0+44resolute` (docs/HOST_SETUP.md).

Image note: `qgis/qgis` sets `PYTHONPATH=/usr/share/qgis/python` (PyQGIS lives there, Python 3.14). The compose file keeps that path first, because the repo's own `qgis/` folder on `/work` would otherwise hide the `qgis` package.

## 2. PostGIS image

| Item | Finding | Source |
|---|---|---|
| Latest stable | `postgis/postgis:18-3.7` → PostgreSQL **18.7**, PostGIS **3.7.0** (GEOS 3.15.1, PROJ 9.9.0). PostgreSQL 19 is still `19rc2` → not used. | [checked: Docker Hub tags API + `SELECT version(); SELECT postgis_full_version();` in the running container] |
| Pin | `postgis/postgis:18-3.7@sha256:50e0ff06abeb94b6722ec9b64ae06adea4271b0c7f200934b81be72a2d7a827a` (the tag itself is rolling, so the digest is the real pin) | [checked: `docker image inspect`] |
| PG 18 data dir | `PGDATA=/var/lib/postgresql/18/docker`, image volume `/var/lib/postgresql` → the named volume is mounted at `/var/lib/postgresql`. | [checked: image config] |

## 3. Census vintages — decided: 2024

| Item | Finding | Source |
|---|---|---|
| TIGER/Line latest | `TIGER2026` exists (directories PRISECROADS, COUSUB, PLACE, AREAWATER, COUNTY, …). | [checked: https://www2.census.gov/geo/tiger/] |
| Cartographic Boundary latest | **`GENZ2025`** (`GENZ2026` returns 404). Files `cb_2025_us_state_500k.zip` (3.2 MB) and `cb_2025_us_county_500k.zip` (11.8 MB). `GENZ2024` has the same names with 2024. | [checked: https://www2.census.gov/geo/tiger/GENZ2025/shp/] |
| ACS 5-year latest in API | **2024** (`/data/2024/acs/acs5` responds). `/data/2025/acs/acs5` and `/data/2026/...` return 404 today. | [checked: https://api.census.gov/data/2024/acs/acs5] |
| ACS 2025 5-year release date | Not found on census.gov during this check. **[assumption]** December 2026; re-check at the start of Phase 1. | — |

ACS 2024 estimates are tabulated on 2024 geography, so names and GEOIDs match TIGER 2024.

**Recommendation:** one vintage for every Census input, **`tiger_year: 2024`, `acs_year: 2024`**,
using `TIGER2024` for roads/COUSUB/PLACE/AREAWATER and `GENZ2024` for state/county
boundaries. Switch everything to 2025 together if ACS 2025 5-year is in the API when
Phase 1 starts. Mixing TIGER 2026 roads with 2024 places is possible (roads have no
GEOID join), but one vintage is easier to explain and audit.
**Approved by the owner on 2026-12-05:** `tiger_year: 2024`, `acs_year: 2024` in `config/regions.yaml`.

## 4. URL patterns (PRD §16)

| Layer | Pattern | Example size | Status |
|---|---|---|---|
| CB state | `https://www2.census.gov/geo/tiger/GENZ{Y}/shp/cb_{Y}_us_state_500k.zip` | 3.2 MB (2025) | [checked] |
| CB county | `https://www2.census.gov/geo/tiger/GENZ{Y}/shp/cb_{Y}_us_county_500k.zip` | 11.8 MB (2025) | [checked] |
| Primary & Secondary Roads | `https://www2.census.gov/geo/tiger/TIGER{Y}/PRISECROADS/tl_{Y}_{SS}_prisecroads.zip` | RI 2026: 0.84 MB | [checked] |
| County subdivisions | `https://www2.census.gov/geo/tiger/TIGER{Y}/COUSUB/tl_{Y}_{SS}_cousub.zip` | — | [checked] |
| Places | `https://www2.census.gov/geo/tiger/TIGER{Y}/PLACE/tl_{Y}_{SS}_place.zip` | — | [checked] |
| Area water | `https://www2.census.gov/geo/tiger/TIGER{Y}/AREAWATER/tl_{Y}_{SSCCC}_areawater.zip` (per county; RI: 44001…44009 = 5 files) | — | [checked] |
| TIGER county list | `https://www2.census.gov/geo/tiger/TIGER{Y}/COUNTY/tl_{Y}_us_county.zip` (national) | — | [checked] |
| Geofabrik | **`https://download.geofabrik.de/north-america/us/{slug}/{slug}-latest.osm.pbf`**. The PRD pattern `north-america/us/{slug}-latest.osm.pbf` now answers `301` to the new path, and `-latest` answers `307` to a dated file (e.g. `rhode-island-261204.osm.pbf`). RI: 52.6 MB, last-modified 2026-12-04. Same layout for connecticut, massachusetts, vermont. | [checked: HEAD requests + https://download.geofabrik.de/north-america/us/] |

The downloader (Phase 1) should store the **resolved dated URL** in `manifest.json` so a run documents exactly which OSM snapshot it used.

## 5. TIGER columns (PRD §8.1)

Read from the remote zip headers with `ogrinfo -so /vsizip/vsicurl/...`:

| Layer | Columns | Status |
|---|---|---|
| `tl_2024_44_prisecroads` / `tl_2026_44_prisecroads` | `LINEARID` String(22), `FULLNAME` String(100), `RTTYP` String(1), `MTFCC` String(5). LineString, EPSG:4269 (NAD83). RI feature count 1266 (2024) / 1270 (2026). | [checked] |
| `tl_2024_44_cousub` | `STATEFP, COUNTYFP, COUSUBFP, COUSUBNS, GEOID(10), GEOIDFQ, NAME, NAMELSAD, LSAD, CLASSFP, MTFCC, FUNCSTAT, ALAND, AWATER, INTPTLAT, INTPTLON`. RI: 40 features. | [checked] |
| `tl_2024_44_place` | `STATEFP, PLACEFP, PLACENS, GEOID(7), GEOIDFQ, NAME, NAMELSAD, LSAD, CLASSFP, PCICBSA, MTFCC, FUNCSTAT, ALAND, AWATER, INTPTLAT, INTPTLON` | [checked] |
| MTFCC / RTTYP code meanings (S1100, S1200, I/U/S/C/M/O) | Not read from the technical documentation yet. **[assumption]** — verify against the value distribution in Phase 1 (`docs/DATA_PROFILE_RI.md`). | — |

Note: `INTPTLAT/INTPTLON` are strings → cast in SQL for Option B (PRD §8.2).

## 6. Census Data API (PRD §16)

| Item | Finding | Status |
|---|---|---|
| Endpoint | `https://api.census.gov/data/{acs_year}/acs/acs5?get=NAME,B01003_001E&for=county%20subdivision:*&in=state:{SS}` and `...&for=place:*&in=state:{SS}` | [checked: URL form; variables endpoint answers] |
| Variable | `B01003_001E` = "Estimate!!Total", concept "Total Population", type int | [checked: https://api.census.gov/data/2024/acs/acs5/variables/B01003_001E.json] |
| **API key** | **Required.** A data query without `key=` is answered with `302` → `https://api.census.gov/data/missing_key.html` and header `x-datawebapi-keyerror: 1`. Metadata endpoints (variables) still work without a key. | [checked] |
| Key signup | https://api.census.gov/data/key_signup.html (free). Store it in `.env` as `CENSUS_API_KEY`. | [checked] |
| Rate limits with a key | Not stated on the pages checked. **[assumption]** not an issue: this project makes ~2 calls per state. | — |

## 7. Connecticut planning regions (PRD §6, §13)

| Item | Finding | Status |
|---|---|---|
| County-equivalents in TIGER 2024 & 2026 | CT AREAWATER files are `tl_{Y}_09110 … 09190` → nine **planning regions** (FIPS 110–190), not the eight legacy counties (001–015). | [checked: TIGER2024 and TIGER2026 AREAWATER listings] |
| Consequence | Use one vintage for TIGER COUSUB and ACS (§3). CT COUSUB GEOIDs include the county-equivalent code, so 2020-era GEOIDs will **not** join to 2022+ data. | [checked: structure]; join behaviour to be shown in Phase 3 |

## 8. National Scenic Byways layer (PRD K6)

| Item | Finding | Status |
|---|---|---|
| Item | "America's Byways", ArcGIS item `8bda53a21f8b4c7ca2fc76523ba2110a`, owner `Mark.Sarmiento_usdot` (USDOT org), public | [checked: https://www.arcgis.com/sharing/rest/content/items/8bda53a21f8b4c7ca2fc76523ba2110a?f=json] |
| Endpoint | `https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/FHWA_ScenicByways_08042026_gdb/FeatureServer/0` (polyline, `maxRecordCount` 2000) | [checked] |
| Fields | `OBJECTID, UniqueID, BywayID, NAME, STATE, IntrinsicQ, NSB_IQ, AAR_IQ, Current_Desig, NSB_Year, AAR_Year, NSB_Ext, AAR_Ext, Shape__Length` | [checked] |
| License | Item license text: "This feature layer is in the public domain." | [checked] |
| Age | Description: "In September 2026, FHWA updated the layer…"; service name dated 08042026; item modified 2026-12-03. | [checked] |
| Coverage (bbox query, so neighbours appear too) | RI: *Revolutionary Heritage Byway* (NSB 2021). CT: *Connecticut State Route 169*, *Merritt Parkway*. MA: *Connecticut River Byway*, *Mohawk Trail Scenic Byway*, *Old King's Highway (Route 6A)*, *The Battle Road Scenic Byway* (AAR) and more (9 features in the MA bbox incl. neighbours). VT: *Connecticut River Byway* (+ NH/NY neighbours). | [checked: `/query` with envelope] |

Conclusion for Phase 1: the layer looks usable (public domain, recent, covers all
three states). Final decision with feature counts after clipping goes to `docs/DECISIONS.md`.

## 9. OpenStreetMap attribution (PRD §6)

| Item | Finding | Status |
|---|---|---|
| Guideline | OSMF Attribution Guideline, adopted 2021-06-25. "© OpenStreetMap contributors" is an acceptable form. | [checked: https://osmfoundation.org/wiki/Licence/Attribution_Guidelines] |
| Printed maps & PDFs | "For a printed map and similar media (that is ebooks, PDFs and so on), the credit must appear beside the map if that is where other such credits appear … **The URL to openstreetmap.org/copyright must be printed out.**" | [checked: section "Books, magazines, and printed maps"] |

**PRD correction proposed:** the footer text in PRD §6 lacks the URL. Proposed footer:
`Map data © OpenStreetMap contributors (ODbL), openstreetmap.org/copyright · US Census Bureau TIGER/Line & Cartographic Boundary Files · Portfolio demo — not for navigation`

## 10. ETL image

| Item | Finding | Status |
|---|---|---|
| Base | `ghcr.io/osgeo/gdal:ubuntu-small-3.12.4@sha256:9acfdf96…843971` → Ubuntu 24.04.4, **Python 3.12.3**, GDAL 3.12.4 (CLI and `osgeo` bindings from the same build), PROJ 9.8.1. | [checked: running the image] |
| Why not 3.13.3 | `ubuntu-small-3.13.3` is based on Ubuntu 26.04 with Python 3.14, not the 3.12 the project brief asks for. | [checked] |
| Why not `python:3.12-slim` + Debian GDAL | Debian's `python3-gdal` targets the distro Python, not 3.12 from the python image; building GDAL bindings by hand adds work with no benefit. | reasoning |
| pyogrio | Built from source (`--no-binary pyogrio`) against the image's libgdal; the build asserts `pyogrio.__gdal_version_string__ == osgeo.gdal.__version__` (both 3.12.4). The PyPI wheel would bundle its own libgdal. | [checked: build output "GDAL match: 3.12.4"] |
| osmium-tool | `1.16.0-1build1` from Ubuntu 24.04 apt, pinned. | [checked] |
| Known limitation | venv numpy 2.5.5 shadows the system numpy 1.26 that `osgeo.gdal_array` was compiled against, so `gdal_array` fails to import. Not used (vector-only pipeline). | [checked] |
| pymupdf 2.2 | Pulls `pymupdf4llm`, `pymupdf_layout` and `onnxruntime` as dependencies (adds image size, unused). | [checked: pip output] |
| Lock | Every transitive package pinned in `docker/etl/constraints.txt`. | — |

## 11. Fonts

| Item | Finding | Status |
|---|---|---|
| Source | Noto Sans **v2.015** (2024-11-20), official repo `notofonts/latin-greek-cyrillic`, release asset `NotoSans-v2.015.zip` (sha256 `0c34df07…b958f5`). | [checked: GitHub releases API] |
| Files kept | `NotoSans-{Regular,Bold,Italic,BoldItalic,Condensed,CondensedBold,CondensedItalic}.ttf` from `NotoSans/full/ttf/` + `OFL.txt`. Checksums in `qgis/fonts/SHA256SUMS`. | [checked] |

## 12. Secret scanning

gitleaks **v8.30.1** via Docker (`zricethezav/gitleaks:v8.30.1@sha256:c00b6bd0…abbb7f`), so the host needs no Python. Hook: `.githooks/pre-commit` → `scripts/secret-scan.sh staged`, enabled with `make hooks` (`core.hooksPath`).

## 13. Working CRS (PRD §7.3, §9.1)

| Item | Finding | Status |
|---|---|---|
| EPSG:5070 | NAD83 / Conus Albers: `+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5`. Meridian convergence: Pittsfield +13.7°, Boston +15.0°, Provincetown +15.6°, Greenwich +13.5°, Providence +14.8°, Burlington VT +13.7° → pages not north-up. | [checked: pyproj 3.8.0, PROJ 9.8.1, EPSG db v12.029, 2026-12-05] |
| EPSG:26986 | NAD83 / Massachusetts Mainland: `+proj=lcc +lat_0=41 +lon_0=-71.5 +lat_1=42.6833 +lat_2=41.7167 +x_0=200000 +y_0=750000`, metres. Convergence at the same points: −1.2°, +0.3°, +0.9°, −1.4°, +0.1°, −1.1°. | [checked: same] |
| Decision | `atlas.crs: "EPSG:26986"` (docs/DECISIONS.md D8). Config validator accepts any projected metre CRS (checked with pyproj). | — |

## 14. Natural Earth admin-0 countries (context land outside the US)

| Item | Finding | Status |
|---|---|---|
| Why | Vermont proof (Phase 4): Canada was drawn in the sea colour because Census CB files cover the US only. | [checked: docs/proof_add_region/] |
| Version | 5.1.1 (download page and `ne_10m_admin_0_countries.VERSION.txt` in the zip). | [checked: naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-countries/, 2026-12-05] |
| URL | `https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip` (HTTP 200, 4,930,492 bytes, sha256 `ce1ac703…5138a7f6`). The link on the download page (`…/http//www.naturalearthdata.com/download/…`) returned HTTP 500. | [checked: curl, 2026-12-05] |
| License | "All versions of Natural Earth raster + vector map data found on this website are in the public domain." Credit is optional. | [checked: naturalearthdata.com/about/terms-of-use/] |
| Fields | `ADM0_A3` (e.g. `CAN`), `NAME`; EPSG:4326. | [checked: ogrinfo] |
