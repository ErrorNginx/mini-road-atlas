> **Portfolio demo — not client work**

# Mini Road Atlas

An automated pipeline that turns public data (US Census TIGER + OpenStreetMap) into a
Letter-size road atlas PDF: one style template, one command (`make atlas`), and more
regions added through one line of config.

**Status:** Phase 0 (foundation). The pipeline stages are placeholders; this README is a skeleton
and will be completed in Phase 4 with real build times, screenshots and QA results.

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
make atlas                  # TODO: not implemented yet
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

_TODO (Phase 4): table from real runs, with PC specs and date._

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
