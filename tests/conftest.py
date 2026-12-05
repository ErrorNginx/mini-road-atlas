"""Shared fixtures, plus the QA report plugin: `pytest --qa-report output/qa_report.json`
writes every test outcome, the PDF facts and the build timings into one JSON file."""
import json
import re
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def db():
    psycopg = pytest.importorskip("psycopg")
    try:
        con = psycopg.connect(connect_timeout=5)
    except psycopg.OperationalError as e:
        pytest.skip(f"database not reachable: {e}")
    con.autocommit = True
    yield con
    con.close()


@pytest.fixture
def q(db):
    def run(sql, params=None):
        with db.cursor() as cur:
            cur.execute(sql, params or ())
            return cur.fetchall()
    return run


# ------------------------------------------------------------------ QA report
def pytest_addoption(parser):
    parser.addoption("--qa-report", default=None, help="write a JSON QA report to this path")


_results: list[dict] = []


def pytest_runtest_logreport(report):
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        _results.append({"test": report.nodeid.split("::", 1)[-1],
                         "outcome": "skipped" if report.skipped else report.outcome,
                         "seconds": round(report.duration, 2),
                         "message": str(report.longrepr).splitlines()[-1][:400]
                         if report.failed else None})


def _last_build(log: Path) -> dict:
    """Stage timings of the last `make atlas` block in output/build_log.txt."""
    if not log.exists():
        return {}
    blocks = log.read_text().split("=== make atlas ")
    last = blocks[-1] if len(blocks) > 1 else ""
    started = last.split(" ===", 1)[0].strip() if last else None
    stages = {m[1]: float(m[3]) for m in re.finditer(
        r"stage=(\w+)\tstatus=(\w+)\tseconds=([\d.]+)", last)}
    return {"started": started, "stage_seconds": stages}


def pytest_sessionfinish(session, exitstatus):
    path = session.config.getoption("--qa-report")
    if not path:
        return
    pdf = ROOT / "output" / "atlas.pdf"
    facts: dict = {}
    if pdf.exists():
        import pymupdf
        with pymupdf.open(pdf) as d:
            facts = {"pages": d.page_count, "size_mb": round(pdf.stat().st_size / 1e6, 2),
                     "fonts": sorted({f[3].split("+")[-1] for i in range(d.page_count)
                                      for f in d[i].get_fonts()})}
    for name in ("assemble_log.json", "pages/render_log.json"):
        f = ROOT / "output" / name
        if f.exists():
            facts[name.split("/")[-1].replace(".json", "")] = json.loads(f.read_text())
    counts = {o: sum(r["outcome"] == o for r in _results) for o in ("passed", "failed", "skipped")}
    report = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "result": counts,
              "status": "pass" if counts["failed"] == 0 and exitstatus == 0 else "fail",
              "pdf": facts, "build": _last_build(ROOT / "output" / "build_log.txt"),
              "tests": _results}
    Path(path).write_text(json.dumps(report, indent=2) + "\n")
