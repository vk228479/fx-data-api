"""
A small REST API over a PostgreSQL table of GBP/USD 1-minute bid/ask candles.

  pip install -r api/requirements.txt
  cd api
  uvicorn main:app --reload           then open http://127.0.0.1:8000/docs to try every endpoint

Endpoints
  GET /health                          is the database reachable?
  GET /prices?start=...&end=...        1-minute prices between two times (at most 1 day)
  GET /days/{day}                      one UTC day's open / high / low / close and range (mid prices)

All times are UTC. Values go to PostgreSQL as query parameters (%(name)s), never pasted into the SQL text,
so a request like ?start='; DROP TABLE gbpusd_1min;-- is just an invalid date, not an attack (SQL injection).
"""

import os
from datetime import date
from datetime import datetime
from datetime import timedelta

import psycopg
from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import Query
from psycopg.rows import dict_row
from pydantic import BaseModel

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://trader:learn@localhost:5432/fx")
MAX_RANGE = timedelta(days=1)

app = FastAPI(title="GBP/USD prices", description="1-minute GBP/USD bid/ask from Dukascopy, stored in PostgreSQL")


class Price(BaseModel):
    ts: datetime
    bid: float
    ask: float
    mid: float


class Day(BaseModel):
    day: date
    minutes: int
    open: float
    high: float
    low: float
    close: float
    range_pips: float


def query(sql: str, params: dict | None = None) -> list[dict]:
    """Run one SQL query and return the rows as dicts. A new connection per request keeps this simple
    (a real service would use a connection pool)."""
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        return conn.execute(sql, params or {}).fetchall()


@app.get("/health")
def health() -> dict:
    try:
        query("SELECT 1")
    except psycopg.OperationalError as e:
        raise HTTPException(status_code=503, detail=f"database not reachable: {e}") from e
    return {"status": "ok"}


@app.get("/prices", response_model=list[Price])
def prices(
    start: datetime = Query(description="from (inclusive), e.g. 2026-11-05T14:30:00Z"),
    end: datetime = Query(description="to (exclusive), at most 1 day after start"),
) -> list[dict]:
    if end <= start:
        raise HTTPException(status_code=400, detail="end must be after start")
    if end - start > MAX_RANGE:
        raise HTTPException(status_code=400, detail="at most 1 day per request")
    return query(
        """
        SELECT ts,
               bid_close::float8                     AS bid,
               ask_close::float8                     AS ask,
               ((bid_close + ask_close) / 2)::float8 AS mid
        FROM gbpusd_1min
        WHERE ts >= %(start)s AND ts < %(end)s
        ORDER BY ts
        """,
        {"start": start, "end": end},
    )


@app.get("/days/{day}", response_model=Day)
def day_summary(day: date) -> dict:
    rows = query(
        """
        SELECT %(day)s::date                                                        AS day,
               count(*)                                                             AS minutes,
               ((array_agg(bid_open + ask_open ORDER BY ts))[1] / 2)::float8        AS open,
               (max((bid_high + ask_high) / 2))::float8                             AS high,
               (min((bid_low + ask_low) / 2))::float8                               AS low,
               ((array_agg(bid_close + ask_close ORDER BY ts DESC))[1] / 2)::float8 AS close
        FROM gbpusd_1min
        WHERE ts >= %(day)s::date AND ts < %(day)s::date + 1
        """,
        {"day": day},
    )
    row = rows[0]
    if row["minutes"] == 0:
        raise HTTPException(status_code=404, detail=f"no prices for {day} (weekend, holiday or outside the data)")
    row["range_pips"] = round((row["high"] - row["low"]) / 0.0001, 1)
    return row
