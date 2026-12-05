> **Portfolio demo — not client work**

# Mini Road Atlas

An automated pipeline that turns public data (US Census TIGER + OpenStreetMap) into a
Letter-size road atlas PDF: one style template, one command (`make atlas`), and more
regions added through one line of config.

![Overview page](output/preview/overview_v1.png)

## What and why

Can one map style be applied to many regions automatically, so that every page reads the
same way and the index never disagrees with the maps? This project answers that for
southern New England (Rhode Island, Connecticut, Massachusetts): it downloads public
data, cleans it in PostGIS, computes the page layout and the city index from one table
(`carto.atlas_pages`), renders every page headless with one QGIS template, and assembles
a PDF with cover, overview, state pages, city index, legend and data sources. Adding a
state is a one-line config change (proved with Vermont below).

## Architecture

```mermaid
flowchart LR
  cfg[config/regions.yaml] --> dl
  subgraph etl [etl container: Python, GDAL, osmium]
    dl[01 download<br/>TIGER, Cartographic Boundary,<br/>ACS API, Geofabrik, FHWA byways] --> load[02 load<br/>ogr2ogr, osmium]
  end
  load --> raw[(PostGIS<br/>schema raw)]
  raw --> tr[03 transform<br/>etl/sql/*.sql + pages.py]
  tr --> carto[(schema carto<br/>roads, places, poi, water,<br/>atlas_pages, grid_cells, place_index)]
  carto --> render
  subgraph qgis [qgis container: QGIS 4.4 headless]
    render[04 render<br/>atlas_template.qgz] 
  end
  render -- printed labels --> idx[95_index_printed.sql]
  idx --> carto
  render --> asm[05 assemble<br/>reportlab, pypdf, pymupdf]
  carto --> asm
  asm --> pdf[output/atlas.pdf]
  pdf --> qa[06 qa<br/>pytest -> qa_report.json]
```

**`carto.atlas_pages` is the single source of truth.** Each row is one map page: its
footprint (a rectangle on the ground), scale, orientation and grid size, computed by
[etl/py/pages.py](etl/py/pages.py) from the state outline and the frame size in config.
QGIS draws whatever footprint the row says (atlas coverage layer), the grid cells
(`carto.grid_cells`) are cut from the same footprint, and the city index
(`carto.place_index`) is a spatial join of town points with those cells. Because pages,
grid and index come from one geometry, the index cannot point to the wrong page or cell;
`tests/test_output.py` still checks every index entry against the text and grid
position printed in the PDF.

The index lists only towns whose label QGIS actually printed: the render step records
QGIS's labeling results per page, and [etl/sql/95_index_printed.sql](etl/sql/95_index_printed.sql)
keeps those ([docs/DECISIONS.md](docs/DECISIONS.md) D11).

Working CRS: EPSG:26986 (NAD83 / Massachusetts Mainland, metres), chosen so pages are
north-up across New England (D8). Versions are pinned: QGIS 4.4.0 (host and Docker),
PostgreSQL 18.7 / PostGIS 3.7.0, GDAL 3.12.4 ([docs/VERIFICATION.md](docs/VERIFICATION.md)).

## Quick start

```bash
cp .env.example .env        # set POSTGRES_PASSWORD and CENSUS_API_KEY (free key, see .env.example)
make build                  # build Docker images
make up                     # start PostGIS (host port 5433)
make atlas                  # download, load, transform, render, assemble, QA -> output/atlas.pdf
make test                   # config, page algorithm, data and output tests
```

`make help` lists all targets. Native QGIS (to edit the style template), fonts and the
`atlas` database service: [docs/HOST_SETUP.md](docs/HOST_SETUP.md) and
[docs/STYLE_WORKFLOW.md](docs/STYLE_WORKFLOW.md).

## Adding a region

Only [config/regions.yaml](config/regions.yaml) changes:

```diff
   - {code: MA, fips: "25", name: Massachusetts, geofabrik: massachusetts, enabled: true}
-  # - {code: VT, fips: "50", name: Vermont, geofabrik: vermont, enabled: false}
+  - {code: VT, fips: "50", name: Vermont, geofabrik: vermont, enabled: true}
```

Then `make atlas`. Proof run with log and preview: [docs/proof_add_region/](docs/proof_add_region/).

Proof run of 2026-12-05: with only that line changed, `make atlas` produced 17 pages
(Vermont as 3 portrait pages at 1:750,000) and all tests passed. The first run also
exposed real gaps that were then fixed in code and the proof repeated: Canada was drawn
as sea (fixed with Natural Earth context land), and Vermont has city/town pairs with the
same name ("Barre (city)", "Barre (town)" now). Details:
[docs/proof_add_region/README.md](docs/proof_add_region/README.md). Vermont is disabled
again in the final atlas (owner decision).

## Screenshots

| Overview | Connecticut |
|---|---|
| ![Overview](output/preview/overview_v1.png) | ![Connecticut](output/preview/ct_v1.png) |
| **Massachusetts — Southeast** | **City index** |
| ![Massachusetts Southeast](output/preview/ma_southeast_v1.png) | ![City index](output/preview/index_v1.png) |

Close-ups of the label review rounds: [docs/LABEL_ITERATIONS.md](docs/LABEL_ITERATIONS.md).

## Build time

`make clean && make atlas` on 2026-12-05, Intel Core i3-10100 (4 cores / 8 threads),
16 GB RAM, Ubuntu 26.04, Docker 29.10.1; RI + CT + MA; raw downloads already present
(`make clean` keeps `data/raw/`, the download stage re-checks the 80 files). Stage times
from `output/build_log.txt`:

| Stage | Seconds |
|---|---|
| download (0 new, 80 checked) | 30.0 |
| load (ogr2ogr, osmium) | 26.6 |
| transform (SQL, pages) | 12.9 |
| render (6 map pages + legend, headless QGIS) + printed-label index | 26.8 |
| assemble | 2.9 |
| qa | 6.8 |
| **total** | **107 (1 min 47 s)** |

Output: `output/atlas.pdf`, 12 pages (cover, overview, 5 state pages, 3 index pages,
legend, sources), 11.37 MB, 488 index entries.

A cold start also downloads about 600 MB (OSM extracts RI 52.6 MB, CT 217.8 MB, MA
312.5 MB, plus Census files). A full cold run was not timed: it depends mostly on the
download servers (the Vermont extract came at about 40 KB/s from Geofabrik on the same
evening, docs/proof_add_region/).

## QA

`make qa` runs [tests/test_output.py](tests/test_output.py) on the finished PDF and writes
`output/qa_report.json` (test outcomes, page count, size, fonts, stage timings).
`make test` also runs the config, page-algorithm and data tests.

| What is tested | How |
|---|---|
| Page count = cover + overview + map pages + index pages + legend + sources | PDF vs `carto.atlas_pages` |
| Every page is Letter, orientation as in `atlas_pages` | page boxes |
| Fonts | only Noto Sans, all embedded (no fallback) |
| Map pages are vector | no images on map pages, text and vector drawings present |
| OSM attribution on every map page | PDF text |
| City index | 10 random towns (fixed seed) printed on their page; **every** index entry printed inside its grid cell, cells measured from the grid labels on the page |
| Data | SRID, valid geometries, feature counts in locked ranges, must-have towns, footprints contain roads, index cell contains the town point (geometric) |
| Page algorithm | unit tests: orientation, scale choice, recursive split, overrides |
| File size | reported; warning above 25 MB |

Last result (2026-12-05, final build above): `make qa` 8 passed, `make test` 77 passed;
fonts in the PDF: Noto Sans Regular, Bold, Italic, Condensed, Condensed Bold, all embedded.

## Limitations

- A demo of a few small states, not a complete atlas. **Not for navigation.**
- Functional styling, not the hand-finished look of a commercial atlas; three label
  review rounds, remaining issues listed in [docs/LABEL_ITERATIONS.md](docs/LABEL_ITERATIONS.md).
- RGB PDF, not a CMYK PDF/X file for a print shop.
- In dense suburbs not every town fits at 1:750,000: those towns are drawn as unlabelled
  dots and left out of the index (71 of 559 towns for RI + CT + MA, listed in
  `output/unprinted_places.tsv` after a build).
- Concurrent routes get one shield: a road carries the number of its highest route class
  (interstate > US > state); where several numbers of that class share a road segment
  (RI 12.3 %, CT 9.7 %, MA 14.0 % of numbered segments, docs/DATA_PROFILE_*.md), only the
  number covering most of it is shown.
- POI completeness (fuel, rest areas) depends on OpenStreetMap.
- Census names: Massachusetts "Town city" names are printed without "Town"
  (e.g. "Agawam"); TIGER water names are only shown where they fit the feature.
- The working CRS suits New England; a region far from Massachusetts would need its own.
- The template was generated by script ([qgis/bootstrap_template.py](qgis/bootstrap_template.py));
  further styling is meant to be done in QGIS desktop.

## Data sources and licenses

- **Code:** MIT, see [LICENSE](LICENSE).
- **Data has its own licenses** and is not covered by the MIT license:
  - Map data © OpenStreetMap contributors, available under the Open Database License
    (ODbL), https://www.openstreetmap.org/copyright (Geofabrik extracts).
  - US Census Bureau TIGER/Line, Cartographic Boundary files and ACS 5-year estimates
    (vintage 2024): public domain (US government work).
  - FHWA America's Byways: public domain.
  - URLs, vintages, download dates and attribution texts per source: [DATA_SOURCES.md](DATA_SOURCES.md).
- **Fonts:** Noto Sans, SIL Open Font License 1.1 ([qgis/fonts/OFL.txt](qgis/fonts/OFL.txt)).

## Repository layout

| Path | Purpose |
|---|---|
| `config/regions.yaml` | The only configuration file (regions, CRS, page sizes, filters, label thresholds) |
| `etl/` | Download, load (`ogr2ogr`, `osmium`), transform (numbered SQL + Python) |
| `qgis/` | Style template, styles (`.qml`), SVG symbols, fonts, service file example |
| `render/` | Headless rendering, PDF assembly, previews |
| `tests/` | Config, page-algorithm, data and output tests |
| `docker/` | Dockerfiles for the `etl` and `qgis` images |
| `docs/` | PRD, verification log, decisions, data profiles, label iterations |
