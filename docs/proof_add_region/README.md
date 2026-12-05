# Proof: adding a region through config only (Vermont)

PRD §12 / Phase 4 task 3. Rule: change only `config/regions.yaml`, run `make atlas`.

## Decision

The owner chose on 2026-12-05 to keep Vermont disabled in the final atlas (PRD K1:
RI, CT, MA); the VT line in `config/regions.yaml` is a comment again. Fixtures for VT stay
in the tests, so re-enabling it is still a one-line change.

## Run 1 — 2026-12-05 21:57 (commit 9f18270 + config change)

- Diff: [config.diff](run1_config.diff) (one line in `config/regions.yaml`).
- `make atlas` finished without any other change: [make_atlas.log](run1_make_atlas.log).
  Download 1286.7 s (Geofabrik served the Vermont extract at about 40 KB/s that evening),
  load 42.8 s, transform 20.0 s, render 35.7 s, assemble 4.3 s, qa 10.3 s (8 passed).
  17 pages, Vermont = 3 portrait pages at 1:750,000 (Northwest, Northeast, South),
  overview switched to portrait 1:2,000,000.
- `make test`: [make_test_before_fixtures.log](make_test_before_fixtures.log). Three
  test-suite bugs, no pipeline bug: count ranges and must-have places for a new region
  failed instead of skipping (`KeyError: 'VT'`), and a page unit test depended on which
  regions the repo config enables. Fixed in the tests.
- Output problems found and fixed in code (not config):
  1. Canada drawn in the sea colour: Census CB covers only the US. Fix: Natural Earth
     countries as grey context land (docs/VERIFICATION.md §14).
  2. Vermont has city/town pairs with the same name (Barre, Newport, Rutland,
     St. Albans): now "Barre (city)" / "Barre (town)" in map and index; new test
     `test_place_names_are_unique_per_state`.
  3. TIGER abbreviation "Lk Champlain" spelled out as "Lake Champlain".
- Fixtures added after the run (expected counts, must-have places for VT).

## Run 2 — after the fixes

2026-12-05 22:28, after commit 01da6e5 (fixes above, VT disabled again), then only the
config line was changed again.

- Diff: [run2_config.diff](run2_config.diff): outside this folder only
  `config/regions.yaml` changed (1 line).
- `make atlas`: [run2_make_atlas.log](run2_make_atlas.log), no manual step. Download
  42.0 s (0 downloaded, 115 unchanged: the VT files came from run 1), load 29.4 s, transform 18.5 s, render
  28.2 s, assemble 3.8 s, qa 8.7 s (8 passed) — 1 min 30 s for data, 2 min 11 s in total.
- `make test`: [run2_make_test.log](run2_make_test.log), 83 passed.
- QA report: [run2_qa_report.json](run2_qa_report.json).
- Result: 17 pages, 15.81 MB; Vermont pages 8–10; index 730 entries; 85 of 815 shown
  towns not printed for lack of room.
- Previews: [run2_overview_with_vt.png](run2_overview_with_vt.png),
  [run2_vt_northwest.png](run2_vt_northwest.png), [run2_vt_south.png](run2_vt_south.png)
  (Canada now grey context; compare [run1_vt_northwest.png](run1_vt_northwest.png)).
