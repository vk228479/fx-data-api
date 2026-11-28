"""
Create the gbpusd_1min table and fill one day (27 Oct 2026) with MADE-UP prices - for CI and quick local tries.

The prices are a random walk, not market data (real data isn't published in this repository: see the README).
The same seed always gives the same day, so tests are repeatable.

  DATABASE_URL=postgresql://trader:learn@localhost:5432/fx python api/seed.py     (an EMPTY database)
"""

import os
import random
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path

import psycopg

SCHEMA = Path(__file__).resolve().parent.parent / "schema.sql"
DAY = datetime(2026, 10, 27, tzinfo=timezone.utc)
MINUTES = 1430  # a trading day has a few gaps, like the real data
SPREAD = 0.00006


def synthetic_day(seed: int = 42) -> list[tuple]:
    rng = random.Random(seed)
    rows, mid = [], 1.3340
    for i in range(MINUTES):
        open_ = mid
        mid = round(mid + rng.gauss(0, 0.00005), 5)
        high = round(max(open_, mid) + abs(rng.gauss(0, 0.00002)), 5)
        low = round(min(open_, mid) - abs(rng.gauss(0, 0.00002)), 5)
        bid = (open_, high, low, mid)
        ask = tuple(round(p + SPREAD, 5) for p in bid)
        rows.append((DAY + timedelta(minutes=i), *bid, *ask, rng.randint(5, 60)))
    return rows


def main() -> None:
    url = os.environ.get("DATABASE_URL", "postgresql://trader:learn@localhost:5432/fx")
    rows = synthetic_day()
    with psycopg.connect(url) as conn:
        conn.execute(SCHEMA.read_text())
        with conn.cursor().copy(
            "COPY gbpusd_1min (ts, bid_open, bid_high, bid_low, bid_close, ask_open, ask_high, ask_low, ask_close,"
            " volume) FROM STDIN"
        ) as copy:
            for row in rows:
                copy.write_row(row)
    print(f"loaded {len(rows)} made-up minutes for {DAY:%Y-%m-%d}")


if __name__ == "__main__":
    main()
