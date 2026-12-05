"""Data tests on schema carto (PRD §10.2). Needs a built database (make data)."""
from pathlib import Path

import pytest
import yaml

from etl.py import config as cfgmod

FIX = Path(__file__).parent / "fixtures"
CFG = cfgmod.load()
STATES = [r.code for r in CFG.enabled_regions]
GEOM_TABLES = ["boundaries", "roads", "places", "poi", "water", "byways",
               "atlas_pages", "grid_cells"]


def test_all_geometries_use_the_config_crs(q):
    rows = q("""SELECT f_table_name, f_geometry_column, srid FROM geometry_columns
                WHERE f_table_schema = 'carto'""")
    assert {r[0] for r in rows} >= set(GEOM_TABLES)
    bad = [r for r in rows if r[2] != CFG.srid]
    assert not bad, f"not {CFG.crs}: {bad}"


@pytest.mark.parametrize("table", GEOM_TABLES)
def test_no_empty_or_invalid_geometries(q, table):
    cols = q("""SELECT f_geometry_column FROM geometry_columns
                WHERE f_table_schema='carto' AND f_table_name=%s""", (table,))
    for (col,) in cols:
        (n,) = q(f"""SELECT count(*) FROM carto.{table}
                     WHERE {col} IS NULL OR ST_IsEmpty({col}) OR NOT ST_IsValid({col})""")[0]
        assert n == 0, f"carto.{table}.{col}: {n} empty/invalid geometries"


EXPECTED = yaml.safe_load((FIX / "expected_counts.yaml").read_text())
COUNT_SQL = {
    "roads": "SELECT count(*) FROM carto.roads WHERE state=%s",
    "places": "SELECT count(*) FROM carto.places WHERE state=%s",
    "poi_keep": "SELECT count(*) FROM carto.poi WHERE state=%s AND keep",
    "water": "SELECT count(*) FROM carto.water WHERE state=%s",
    "byways": "SELECT count(*) FROM carto.byways WHERE state=%s",
}


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize("what", list(COUNT_SQL))
def test_feature_counts_in_locked_range(q, state, what):
    if state not in EXPECTED:  # a newly added region: ranges are locked from its first run
        pytest.skip(f"{state}: no locked ranges yet; after the first run add them to "
                    "tests/fixtures/expected_counts.yaml")
    lo, hi = EXPECTED[state][what]
    (n,) = q(COUNT_SQL[what], (state,))[0]
    assert n > 0 or what == "byways", f"{state} {what}: no features"
    assert lo <= n <= hi, f"{state} {what}: {n} outside locked range [{lo}, {hi}]"


MUST = yaml.safe_load((FIX / "must_have_places.yaml").read_text())


@pytest.mark.parametrize("state", STATES)
def test_must_have_places_exist_and_are_indexed(q, state):
    if state not in MUST:
        pytest.skip(f"{state}: no must-have places yet; add them to "
                    "tests/fixtures/must_have_places.yaml")
    for name in MUST[state]:
        rows = q("""SELECT pl.population, pl.rank, i.page_no FROM carto.places pl
                    LEFT JOIN carto.place_index i ON i.place_id = pl.place_id AND i.is_primary
                    WHERE pl.state=%s AND pl.name=%s""", (state, name))
        assert len(rows) == 1, f"{state} {name}: expected 1 place, found {len(rows)}"
        pop, rank, page = rows[0]
        assert pop and pop > 0, f"{state} {name}: no population"
        assert page is not None, f"{state} {name}: not in the index"


def test_page_numbers_unique_and_consecutive(q):
    nos = [r[0] for r in q("SELECT page_no FROM carto.atlas_pages ORDER BY page_no")]
    assert nos == list(range(2, 2 + len(nos))), nos
    kinds = q("SELECT kind FROM carto.atlas_pages WHERE page_no = 2")
    assert kinds == [("overview",)]


def test_every_footprint_contains_a_road(q):
    rows = q("""SELECT p.page_no FROM carto.atlas_pages p WHERE NOT EXISTS (
                  SELECT 1 FROM carto.roads r WHERE ST_Intersects(r.geom, p.footprint))""")
    assert not rows, f"pages without roads: {rows}"


def test_every_enabled_state_has_pages(q):
    got = {r[0] for r in q("SELECT DISTINCT state FROM carto.atlas_pages WHERE kind='state'")}
    assert got == set(STATES)


def test_index_cell_contains_the_place_point(q):
    """Geometric test: the referenced cell really contains the place (not a string test)."""
    rows = q("""SELECT i.name, i.page_no, i.cell_label FROM carto.place_index i
                JOIN carto.places pl ON pl.place_id = i.place_id
                JOIN carto.grid_cells g ON g.page_no = i.page_no AND g.cell_label = i.cell_label
                WHERE NOT ST_Intersects(g.geom, pl.geom)""")
    assert not rows, f"index rows pointing at the wrong cell: {rows[:5]}"
    (missing,) = q("""SELECT count(*) FROM carto.place_index i LEFT JOIN carto.grid_cells g
                      ON g.page_no = i.page_no AND g.cell_label = i.cell_label
                      WHERE g.page_no IS NULL""")[0]
    assert missing == 0


def test_each_shown_place_has_at_most_one_primary_entry(q):
    # before the render every shown place has one (provisional) primary page; after it,
    # a place whose label QGIS could not print has none (95_index_printed.sql)
    rows = q("""SELECT pl.name, count(i.place_id) FILTER (WHERE i.is_primary),
                       bool_or(i.printed IS NULL)
                FROM carto.places pl LEFT JOIN carto.place_index i USING (place_id)
                WHERE pl.rank <= %s GROUP BY pl.place_id, pl.name
                HAVING count(i.place_id) FILTER (WHERE i.is_primary) > 1
                    OR (count(i.place_id) FILTER (WHERE i.is_primary) = 0
                        AND bool_or(i.printed IS NULL))""",
             (CFG.max_rank_shown,))
    assert not rows, rows[:5]


def test_primary_entries_are_printed(q):
    (n,) = q("SELECT count(*) FROM carto.place_index WHERE is_primary AND printed IS FALSE")[0]
    assert n == 0


def test_hidden_places_are_not_indexed(q):
    (n,) = q("""SELECT count(*) FROM carto.place_index i JOIN carto.places pl USING (place_id)
                WHERE pl.rank > %s""", (CFG.max_rank_shown,))[0]
    assert n == 0


def test_dropped_poi_have_a_reason(q):
    (n,) = q("SELECT count(*) FROM carto.poi WHERE NOT keep AND drop_reason IS NULL")[0]
    assert n == 0


def test_kept_fuel_respects_min_spacing(q):
    (n,) = q("""SELECT count(*) FROM carto.poi a JOIN carto.poi b
                ON a.poi_id < b.poi_id AND ST_DWithin(a.geom, b.geom, %s)
                WHERE a.keep AND b.keep AND a.poi_type='fuel' AND b.poi_type='fuel'""",
             (CFG.filters["fuel_min_spacing_m"],))[0]
    assert n == 0


def test_shielded_roads_have_a_ref(q):
    (n,) = q("SELECT count(*) FROM carto.roads WHERE shield_type IS NOT NULL AND ref IS NULL")[0]
    assert n == 0


def test_place_names_are_unique_per_state(q):
    rows = q("""SELECT state, name, count(*) FROM carto.places
                GROUP BY state, name HAVING count(*) > 1""")
    assert not rows, f"ambiguous index names: {rows}"
