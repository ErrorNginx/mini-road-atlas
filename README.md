> **Portfolio demo — not client work**

# Mini Road Atlas

An automated pipeline that turns public data (US Census TIGER + OpenStreetMap) into a
Letter-size road atlas PDF: one style template, one command (`make atlas`), and more
regions added through one line of config.

**Status:** Phase 3 done (2026-12-05): `make atlas` builds a 13-page PDF for Rhode Island,
Connecticut and Massachusetts end to end. Styling is a first draft; Phase 4 (style review,
QA report, Vermont via config) will complete this README.

## What and why

_TODO (Phase 4)._

## Architecture

_TODO (Phase 4): mermaid diagram._ The plan is in [docs/PRD.md](docs/PRD.md) §7.

## Quick start

```bash
cp .env.example .env        # set POSTGRES_PASSWORD and CENSUS_API_KEY
make build                  # build Docker images
make up                     # start PostGIS (host port 5433)
make versions               # print tool versions, check host QGIS == container QGIS (4.4.0)
make test
make atlas                  # download, load, transform, render, assemble, QA -> output/atlas.pdf
```

Host setup for native QGIS (template design), fonts and the `atlas` database service:
[docs/HOST_SETUP.md](docs/HOST_SETUP.md).

## Repository layout

| Path | Purpose |
|---|---|
| `config/regions.yaml` | The only configuration file (regions, page sizes, filters) |
| `etl/` | Download, load (`ogr2ogr`, `osmium`), transform (SQL + Python) |
| `qgis/` | Style template, styles, symbols, fonts, service file example |
| `render/` | Headless rendering and PDF assembly |
| `tests/` | Data, page-algorithm and output tests |
| `docker/` | Dockerfiles for the `etl` and `qgis` images |
| `docs/` | PRD, verification log, decisions, workflows |

## Build time

Run of 2026-12-05 on an i3-10100 (4C/8T), 16 GB RAM, Ubuntu 26.04, Docker 29.10.1;
RI + CT + MA, raw files already downloaded (the download stage only re-checks them).
From `output/build_log.txt`:

| Stage | Seconds |
|---|---|
| download (0 new files, 79 checked) | 36.8 |
| load | 24.0 |
| transform | 13.3 |
| render (6 map pages + legend) | 10.5 |
| assemble | 3.2 |
| qa | 6.9 |
| **total `make atlas`** | **95** |

Output: `output/atlas.pdf`, 13 pages, 12.2 MB. A cold run additionally downloads about
600 MB (OSM extracts: RI 52.6 MB, CT 217.8 MB, MA 312.5 MB); not yet timed as one run.
The full table follows in Phase 4.

## Limitations

_TODO (Phase 4)._ See [docs/PRD.md](docs/PRD.md) §14 for the draft list.

## Licenses

- **Code:** MIT, see [LICENSE](LICENSE).
- **Data has its own licenses** and is not covered by the MIT license:
  - OpenStreetMap data © OpenStreetMap contributors, available under the
    Open Database License (ODbL), https://www.openstreetmap.org/copyright
  - US Census Bureau TIGER/Line and Cartographic Boundary files: public domain (US government work).
  - Details per source: [DATA_SOURCES.md](DATA_SOURCES.md).
- **Fonts:** Noto Sans, SIL Open Font License 1.1 ([qgis/fonts/OFL.txt](qgis/fonts/OFL.txt)).
