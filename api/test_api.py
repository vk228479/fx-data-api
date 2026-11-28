"""Tests for the learning API. They need FastAPI and the learn-postgres database running - otherwise they are skipped
(so the trading bot's CI, which has neither, stays green)."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
psycopg = pytest.importorskip("psycopg")
sys.path.insert(0, str(Path(__file__).parent))

import main  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

try:
    main.query("SELECT 1")
except psycopg.OperationalError:
    pytest.skip("learn-postgres database not running", allow_module_level=True)

client = TestClient(main.app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_prices_for_half_an_hour():
    r = client.get("/prices", params={"start": "2026-10-27T14:30:00Z", "end": "2026-10-27T15:00:00Z"})
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 30  # one per minute
    assert all(row["bid"] < row["ask"] for row in rows)
    assert rows[0]["mid"] == pytest.approx((rows[0]["bid"] + rows[0]["ask"]) / 2)


def test_more_than_a_day_is_refused():
    r = client.get("/prices", params={"start": "2026-10-01T00:00:00Z", "end": "2026-10-05T00:00:00Z"})
    assert r.status_code == 400


def test_bad_input_is_rejected_not_run_as_sql():
    r = client.get("/prices", params={"start": "'; DROP TABLE gbpusd_1min;--", "end": "2026-10-27T15:00:00Z"})
    assert r.status_code == 422  # FastAPI: not a valid datetime
    assert client.get("/health").status_code == 200  # the table is still there


def test_day_summary():
    r = client.get("/days/2026-10-27")
    assert r.status_code == 200
    d = r.json()
    assert d["low"] <= d["open"] <= d["high"] and d["low"] <= d["close"] <= d["high"]
    assert d["range_pips"] > 0


def test_migrations_are_at_the_latest_version():
    assert main.query("SELECT version_num FROM alembic_version")[0]["version_num"] == "0002"
    # 0002 added a source column; rows that never set it get the default
    assert main.query("SELECT DISTINCT source FROM gbpusd_1min") == [{"source": "dukascopy"}]


def test_saturday_has_no_prices():
    # FX is closed from Friday 22:00 to Sunday 22:00 UTC, so a Saturday has no rows at all (a Sunday has a few)
    assert client.get("/days/2026-10-24").status_code == 404
