"""Unit tests for etl/py/config.py (no database needed)."""
import copy

import pytest
import yaml

from etl.py import config as c

BASE = yaml.safe_load(c.DEFAULT_PATH.read_text())


def test_repo_config_is_valid():
    cfg = c.load()
    assert cfg.crs == "EPSG:26986" and cfg.srid == 26986
    codes = [r.code for r in cfg.enabled_regions]
    assert codes and codes == [c for c in ["RI", "CT", "MA", "VT"] if c in codes]  # PRD order


@pytest.mark.parametrize("mutate, expected", [
    (lambda d: d["regions"][0].update(fips=44), "fips"),
    (lambda d: d["regions"][0].update(code="ri"), "code"),
    (lambda d: d["regions"][0].update(orientation="square"), "orientation"),
    (lambda d: d["regions"][0].update(pages=9), "pages"),
    (lambda d: d["regions"][0].update(colour="red"), "unknown key"),
    (lambda d: d["regions"].append(dict(d["regions"][0])), "duplicate"),
    (lambda d: d["pages"].update(nice_scales=[500000, 250000]), "strictly increasing"),
    (lambda d: d["pages"]["frame_in"].update(portrait=[9.25, 7.75]), "width must be smaller"),
    (lambda d: d["atlas"].update(crs="EPSG:4326"), "projected CRS in metres"),
    (lambda d: d["atlas"].update(crs="5070"), "EPSG:<code>"),
    (lambda d: d["filters"].pop("fuel_max_dist_m"), "fuel_max_dist_m: missing"),
    (lambda d: [r.update(enabled=False) for r in d["regions"]], "no region has enabled"),
    (lambda d: d["places"].update(rank_breaks=[10000, 25000]), "strictly decreasing"),
    (lambda d: d["places"].update(max_rank_shown=9), "max_rank_shown"),
    (lambda d: d["places"].update(force_label_spacing_m=-1), "force_label_spacing_m"),
])
def test_invalid_configs_fail_with_clear_message(mutate, expected):
    d = copy.deepcopy(BASE)
    mutate(d)
    with pytest.raises(c.ConfigError) as e:
        c.parse(d)
    assert expected in str(e.value)


def test_all_problems_reported_together():
    d = copy.deepcopy(BASE)
    d["regions"][0]["fips"] = 44
    d["pages"]["grid_cols"] = 0
    with pytest.raises(c.ConfigError) as e:
        c.parse(d)
    assert len(e.value.problems) == 2
