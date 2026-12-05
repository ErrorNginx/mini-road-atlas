import pytest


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
