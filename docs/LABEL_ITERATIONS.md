# Label iterations (PRD §12, Phase 4 task 2)

Three review rounds on the densest areas: Boston (page 6), Providence (page 3), Hartford
(page 4), plus the whole overview (page 2). All images are produced by

```bash
docker compose run --rm -T etl python -m render.closeups docs/label_iterations/<round> --tag <tag>
```

(crop of 3.2 × 3.2 in around the city label at 200 dpi, from `output/atlas.pdf`).
Each round's "before" is the previous round's "after"; round 0 is the Phase 3 state.
All runs on 2026-12-05 with RI + CT + MA, EPSG:26986, QGIS 4.4.0 in Docker.

Every setting lives in `qgis/bootstrap_template.py` (template regenerated with
`make template FORCE=1` because the template had no GUI edits yet). The GUI location is
given for each change so the owner can re-tune it in QGIS desktop.

| Round | Shown places | Printed (indexed) | Not printed | Index pages | PDF |
|---|---|---|---|---|---|
| 0 (Phase 3) | 559 | 559, all forced, overlapping | 0 | 4 | 12.16 MB |
| 1 | 559 | 559, all forced, overlapping | 0 | 4 | 11.81 MB |
| 2 | 559 | 480 | 79 | 3 | 11.39 MB |
| 3 | 559 | 488 | 71 | 3 | 11.37 MB |

---

## Round 1 — route shields

Before: [round0/boston_before.png](label_iterations/round0/boston_before.png),
[round0/providence_before.png](label_iterations/round0/providence_before.png),
[round0/hartford_before.png](label_iterations/round0/hartford_before.png)

**Problems seen**
1. State-route shields everywhere ("1", "6", "44" every few millimetres): each TIGER edge
   is a separate feature, and every one got a shield.
2. The same interstate number repeated side by side ("95 95", "93 93") where carriageways
   or concurrent routes are separate features.
3. Shields on tiny segments (ramps, short connectors) crowd out city names.

**Changes** (Layer properties ▸ Labels)

| Layer | Repeat (Placement ▸ Repeat) | Avoid duplicates within (Rendering ▸ Avoid duplicate labels) | Suppress features smaller than (Rendering) |
|---|---|---|---|
| roads_state | 45 → 110 mm | 70 mm (new) | 6 mm (new) |
| roads_us | 55 → 90 mm | 55 mm (new) | 4 mm (new) |
| roads_interstate | 65 → 80 mm | 45 mm (new) | 3 mm (new) |
| overview_roads | 60 → 70 mm | 45 mm (new) | 3 mm (new) |

**Result** — after: [round1/boston_after.png](label_iterations/round1/boston_after.png),
[round1/providence_after.png](label_iterations/round1/providence_after.png),
[round1/hartford_after.png](label_iterations/round1/hartford_after.png).
Shield clutter is gone and no number repeats side by side. **Still wrong:** city labels
are forced (`AllowOverlapIfRequired` on every rank, needed in Phase 3 so the index never
points to an unlabelled town), so they now pile up on each other: "Cambridge" over
"Boston", "Quincy" over "Hingham", "Braintree Town" over "Weymouth Town". Census names
"Braintree Town", "North Attleborough Town" look odd.

## Round 2 — city labels

**Problems seen** (round 1 images)
1. Forced labels overlap each other around Boston and Hartford. Around Boston ~100 towns
   lie within 20 km; at 1:750,000 their labels physically do not all fit.
2. "Agawam Town", "Braintree Town": Census NAME of Massachusetts "Town city" governments.
3. Overview: Boston, Providence and Hartford are missing (the 100k+ cities were not
   forced on the overview and lost against interstate shields).

**Changes**
- Only rank 1 (100k+) is forced; ranks 2–4 are labelled only where there is room
  (Labels ▸ Placement ▸ Overlapping labels: *Never overlap*). Rule-based labeling rules
  `rank 1, always` / `rank 2` / `rank 3` / `rank 4`.
- Sizes: rank 1 11 → 9.5 pt Bold, rank 2 8.5 → 8 pt Bold, rank 3 7.5 → 7 pt,
  rank 4 6.5 pt Regular → Condensed.
- **The index now follows what is printed** (PRD §8.5 "a place not labelled on the map
  must not be in the index"): `render/render_atlas.py` reads QGIS's labeling results for
  every page and writes `output/pages/labels.json`; `etl/py/printed_labels.py` +
  `etl/sql/95_index_printed.sql` keep only printed labels and choose the primary page
  among them (docs/DECISIONS.md D11).
- `etl/sql/40_places.sql`: "X Town" → "X" when NAMELSAD is "X Town city" (13 MA towns,
  no name clash; NAMELSAD keeps the official form). This also lets these towns match their
  OSM node, which is named "Agawam", not "Agawam Town" (all 13 now positioned from OSM).
- Overview: rank 1 forced at 8.5 pt Bold, rank 2 7 pt Regular where there is room.

**Result** — after: [round2/boston_after.png](label_iterations/round2/boston_after.png),
[round2/providence_after.png](label_iterations/round2/providence_after.png),
[round2/hartford_after.png](label_iterations/round2/hartford_after.png),
[round2/overview_after.png](label_iterations/round2/overview_after.png).
No more piles of overlapping small towns; overview shows Boston, Providence, Hartford.
79 of 559 shown places are not printed (left out of the index). **Still wrong:**
"Cambridge" (rank 1, forced) still overlaps "Boston" on page 6 and on the overview;
West Hartford (64k) and Newton (89k) are not printed; the overview labels
"Holly Pond" in the middle of Long Island Sound.

## Round 3 — neighbouring large cities, rank 2 width, water names

**Problems seen** (round 2 images)
1. Two forced rank-1 labels 5 km apart (Cambridge, Boston) overlap.
2. Wide rank-2 labels (8 pt Bold) often find no free spot in dense suburbs.
3. TIGER AREAWATER names some large sea polygons after a small inlet: "Holly Pond"
   (234 km², MTFCC H2051) is part of Long Island Sound; "Apponagansett Riv" (161 km²) is
   in Buzzards Bay; "Cape Cod" (199 km²).

**Changes**
- `etl/sql/40_places.sql`: `label_force` = rank 1 and no larger rank-1 city within
  `places.force_label_spacing_m` (config, 10 km). For a rank-1 city that has such a
  neighbour, `label_positions` lists the label positions on the side away from it
  (Cambridge, west of Boston: `L,TL,BL`). Template: Labels ▸ Placement ▸ *Data defined ▸
  Position priority* = field `label_positions`. On the overview this rule is not forced
  (overview labels are not indexed).
- Rank 2: 8 pt Bold → 7.5 pt Condensed Bold.
- Water labels: marine polygons (MTFCC H2051) only when the name ends in "Bay" or
  "Sound"; duplicate removal within 60 mm (one "Buzzards Bay" per area); TIGER
  abbreviations spelled out ("Riv" → "River", "Hbr" → "Harbor", "Cv" → "Cove").
- Tried and reverted: lowering the obstacle factor of town dots to 0.2 made results
  worse (81 instead of 72 places not printed).

**Result** — after: [round3/boston_after.png](label_iterations/round3/boston_after.png),
[round3/providence_after.png](label_iterations/round3/providence_after.png),
[round3/hartford_after.png](label_iterations/round3/hartford_after.png),
[round3/overview_after.png](label_iterations/round3/overview_after.png).
Cambridge and Boston are both printed without overlapping on page 6; the overview no
longer shows "Holly Pond". 71 of 559 shown places are not printed (RI 2 of 39, CT 22 of
169, MA 47 of 351); all must-have places are printed and indexed (tests pass).

## Known remaining issues (not fixed in v1, PRD §13 "max 3 rounds")

- Unlabelled town dots remain in the densest suburbs (e.g. Somerville, Medford, Newton
  near Boston); those towns are not in the index, by design.
- On page 6 the forced "Cambridge" label touches state-route shields "2" and "3".
- Some state-route numbers near interchanges still sit close to each other where
  different routes meet.
- Neighbouring-state towns are labelled as context on every page (e.g. Attleboro on the
  RI page) and compete for space with the page's own towns.
