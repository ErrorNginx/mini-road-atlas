# Decisions

Each decision lists the evidence it rests on. Numbers come from
`docs/DATA_PROFILE_RI.md` (generated 2026-12-05 from TIGER/Line 2024, ACS 2024 5-year,
OSM Geofabrik snapshot 2026-12-04) unless stated otherwise.

The project owner asked on 2026-12-05 to run Phases 1–3 in one go, so decisions that the
phase prompts reserve for the owner were first taken on the evidence below.

**Status: D1–D11 approved by the project owner on 2026-12-05.** The deviations from the
PRD are listed in docs/PRD.md, "Appendix A".

---

## D1 — City points: Option A (OSM position, Census name + population) — PRD §8.2

| Criterion (PRD §8.2) | Option A | Option B |
|---|---|---|
| Towns/cities labelled (RI) | 39 | 39 |
| Must-have places (Providence, Warwick, Cranston, Pawtucket, Newport) | 5/5 | 5/5 |
| Label position near the real centre | OSM node placed by mappers at the town centre | Census internal point: median 2.54 km, max 7.58 km (Exeter) away from the OSM centre |
| Duplicate names | 0 (Census county subdivisions are the authority) | 0 |

CT and MA (2026-12-05, docs/DATA_PROFILE_CT.md, _MA.md): 120 of 169 CT towns and 218 of
351 MA towns have a matching OSM node (the rest use the Census internal point); median
A↔B distance 1.99 km (CT) and 1.44 km (MA), max 7.55 / 8.53 km.

Implementation (`etl/sql/40_places.sql`): every Census county subdivision (the New England
town/city) is one place; name, GEOID and ACS population come from Census. Its point is the
OSM `place=city|town` node with the same normalised name inside the town polygon; if there
is none, the Census internal point is used and `pos_source = 'census_intpt'` records it.

Why not TIGER PLACE: in RI, 28 of 36 PLACE features are CDPs (villages), and 12 names
appear in both PLACE and COUSUB, so mixing both would double-count cities.

## D2 — Scenic byways: included — PRD K6

FHWA "America's Byways" layer: public domain (item license text), updated September 2026,
1 byway in RI (Revolutionary Heritage Byway, 9.5 km), 2 in CT, several in MA
(docs/VERIFICATION.md §8). Downloaded per state with `where STATE = '<code>'` into
`carto.byways`. Whether and how it is drawn is a styling choice in Phase 2.

## D3 — Road class and `ref` from FEATNAMES, not only RTTYP — deviation from PRD §8.1

PRD §8.1 rule: `RTTYP` I/U/S → interstate/us/state, the rest → secondary, `ref` parsed from
`FULLNAME`. On RI data that rule would classify **727 of 1,266 features (57 %) as
secondary**, because PRISECROADS stores one name per feature and that name is often local
(`Post Rd` is US 1, `Main St` carries several state routes).

TIGER FEATNAMES (same vintage, public domain, ~2.4 MB for RI) lists every name of every
edge. Feature → its edges (TLID) → all their names recovers a route number for 708 of
those 727 features. Rule now used (`etl/sql/30_roads.sql`):

- class = highest route found among all names (Interstate > US > State); none → secondary;
- `ref` = the number of that class covering the most edges (ties: lowest number);
- `ref_ambiguous = true` when that class has more than one number on the feature
  (154 of 1,247 features, 12.3 %, e.g. a long `Main St` that is two different state
  routes in two towns). Their shield may show the number of the longer part only.

Result for RI: interstate 28, us 252, state 967, secondary 19.
Exact per-edge classification would need TIGER EDGES (~21 MB RI, roughly 200 MB for
RI+CT+MA); not done in v1, listed as a limitation.

## D4 — Water: TIGER AREAWATER, polygons ≥ 0.25 km² — PRD §6

| | polygons | ≥ 0.25 km² |
|---|---|---|
| TIGER AREAWATER | 4,669 | 118 |
| OSM natural=water / water=* | 3,144 | 97 |

TIGER is the same vintage and license as the other Census layers, and its large polygons
include Narragansett Bay. The sea itself is drawn as the map background, with
Cartographic Boundary land on top, so OSM coastline processing is not needed.
Threshold: `filters.water_min_area_m2` in config.

## D5 — Page split is recursive — PRD §8.3 step 4

PRD: "split into 2 along the longest axis with overlap, then repeat for each part". A
first implementation split into *n* parts along one axis only; that cannot fit
Massachusetts (≈ 330 × 201 km after buffering) because every vertical strip stays taller
than the portrait frame at 1:750,000 (176 km). Now each half that still does not fit is
halved again along its own longest axis (titles: West/East, then Northwest, …). A
`pages: N` override still means exactly N parts along the longest axis.
(Numbers in this section were measured in EPSG:5070; see D8–D10 for the current result.)

## D6 — Raw layout: one table per layer with a `state` column — Phase 1 task 2

`raw.tiger_roads`, `raw.tiger_cousub`, … each hold every enabled state, tagged by
`state`. Adding a region adds rows, never new table names, so every SQL file works
unchanged for any number of states (needed for the Vermont proof in Phase 4).

## D7 — Census vintage 2024, QGIS 4.4.0

See docs/VERIFICATION.md §1 and §3.

## D8 — Working CRS EPSG:26986 instead of EPSG:5070 — deviation from PRD §7.3 / CLAUDE.md

PRD §9.1 asks for north-up pages; PRD §7.3 names EPSG:5070 (NAD83 / Conus Albers,
central meridian −96°). New England lies 25° east of that meridian, so true north on a
5070 page is rotated **+13.5° to +15.6°** (meridian convergence measured with pyproj 3.8.0 /
PROJ 9.8.1 / EPSG db v12.029, docs/VERIFICATION.md §13). The CT bounding box in 5070 was
153 × 150 km (rotated) instead of 163 × 118 km, which forced a 2-page split.

EPSG:26986 (NAD83 / Massachusetts Mainland, Lambert conformal conic, central meridian
−71.5°, metres) deviates **−1.4° to +0.9°** at the same test points, Vermont included.
It is now `atlas.crs` in `config/regions.yaml`; every SQL file gets it as `:srid`,
`etl/load.sh` as `-t_srs`, `pages.py` and the QGIS template read it from config.
Reverting to 5070 = one config line + `make atlas` + re-bootstrap of the template.
Limitation: a region far from Massachusetts (e.g. Maine) would want its own CRS.

## D9 — `bbox_buffer` = 2.5 % per side (5 % in total) — PRD §8.3 step 1

PRD: "bbox + buffer (e.g. 5 %)". The code added the buffer on each side (10 % total).
Connecticut (163 × 118 km) then needed 130 km of height; a landscape frame at 1:750,000
covers 128.6 km, so CT was split in two, while PRD §5 expects 1 landscape page.
With 2.5 % per side CT fits on one landscape page at 1:750,000 (run 2026-12-05).

## D10 — Each split half is shrunk to the state's land inside it — PRD §8.3 steps 4–5

After D5, Massachusetts (297 × 182 km, the height comes from Nantucket and the Cape)
split into 4 landscape pages; "Southwest" was only **15.2 %** Massachusetts (the rest
CT/NY). Now, after each split, the half is replaced by the extent of the state geometry
inside it (+ buffer) before fitting (`pages.state_shrinkers_from_db`, PostGIS
`ST_Intersection`). Result (2026-12-05): MA = 3 pages, West / Northeast / Southeast,
50.9 % / 39.9 % / 28.9 % MA land; 0.000 km² of MA outside all footprints; 130 places in
overlaps, each with exactly one primary index page. The pure function stays testable:
`shrink` is injected (tests/test_pages.py uses a synthetic L-shaped state).

## D11 — City index built from the labels QGIS really printed — PRD §8.5

PRD §8.5: "a place that is not labelled on the map must not appear in the index". In
Phase 3 every shown place was force-labelled to guarantee this; around Boston that made
labels overlap (docs/LABEL_ITERATIONS.md round 1). Now only rank-1 cities are forced
(`label_force`, `label_positions`, round 3), smaller places are labelled where they fit,
and the render step records which labels QGIS placed on every page
(`QgsLayoutExporter.labelingResults()` → `output/pages/labels.json`).
`etl/sql/95_index_printed.sql` keeps only printed places and picks the primary page among
the pages where the label is printed (farthest from the frame edge, as before).
`tests/test_output.py` checks every index entry against the PDF text and grid cell.
Result 2026-12-05: 488 of 559 shown places are indexed; 71 had no room (listed in
`output/unprinted_places.tsv` by `etl/py/printed_labels.py`; drawn as unlabelled dots).
Consequence: `make render` must run after `make transform` before `make assemble`
(assemble refuses otherwise); `make atlas` does this in order.
