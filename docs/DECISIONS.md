# Decisions

Each decision lists the evidence it rests on. Numbers come from
`docs/DATA_PROFILE_RI.md` (generated 2026-12-05 from TIGER/Line 2024, ACS 2024 5-year,
OSM Geofabrik snapshot 2026-12-04) unless stated otherwise.

The project owner asked on 2026-12-05 to run Phases 1–3 in one go. Decisions that the
phase prompts reserve for the owner (D1, D2, D3) were therefore taken on the evidence
below and are open for review; each can be reverted in one SQL file.

---

## D1 — City points: Option A (OSM position, Census name + population) — PRD §8.2

| Criterion (PRD §8.2) | Option A | Option B |
|---|---|---|
| Towns/cities labelled (RI) | 39 | 39 |
| Must-have places (Providence, Warwick, Cranston, Pawtucket, Newport) | 5/5 | 5/5 |
| Label position near the real centre | OSM node placed by mappers at the town centre | Census internal point: median 2.56 km, max 7.52 km (Foster, Exeter) away from the OSM centre |
| Duplicate names | 0 (Census county subdivisions are the authority) | 0 |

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

## D6 — Raw layout: one table per layer with a `state` column — Phase 1 task 2

`raw.tiger_roads`, `raw.tiger_cousub`, … each hold every enabled state, tagged by
`state`. Adding a region adds rows, never new table names, so every SQL file works
unchanged for any number of states (needed for the Vermont proof in Phase 4).

## D7 — Census vintage 2024, QGIS 4.4.0 — approved by the owner on 2026-12-05

See docs/VERIFICATION.md §1 and §3.
