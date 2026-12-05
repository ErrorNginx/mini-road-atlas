# Proof: adding a region through config only (Vermont)

PRD §12 / Phase 4 task 3. Rule: change only `config/regions.yaml`, run `make atlas`.

## Run 1 — 2026-12-05 21:57 (commit 9f18270 + config change)

- Diff: [config.diff](config.diff) (one line in `config/regions.yaml`).
- `make atlas` finished without any other change: [make_atlas.log](make_atlas.log).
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

RUN2_PLACEHOLDER
