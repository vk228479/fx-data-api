"""
Turn your own downloaded Dukascopy 1-minute GBP/USD Parquet files (BID and ASK folders) into one CSV for PostgreSQL.

The data itself is not in this repository. Point DUKASCOPY_DIR at the folder that holds BID/ and ASK/
(default: ../nautilus-fx/data/dukascopy/GBPUSD next to this repository), then:

  python scripts/export_dukascopy.py
  docker compose exec db psql -U trader -d fx -c "\\copy gbpusd_1min FROM '/import/gbpusd_1min.csv' CSV HEADER"

The CSV goes to import/ (git-ignored; about 200 MB for six years).
"""

import os
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parent.parent
SOURCE = Path(os.environ.get("DUKASCOPY_DIR", REPO.parent / "nautilus-fx" / "data" / "dukascopy" / "GBPUSD"))
OUT = REPO / "import" / "gbpusd_1min.csv"


def load(side: str) -> pd.DataFrame:
    files = sorted((SOURCE / side).glob("*.parquet"))
    if not files:
        raise SystemExit(f"No Parquet files in {SOURCE / side} - set DUKASCOPY_DIR")
    df = pd.concat(pd.read_parquet(f) for f in files)
    return df[["open", "high", "low", "close", "volume"]].add_prefix(f"{side.lower()}_")


def main() -> None:
    bid, ask = load("BID"), load("ASK")
    both = bid.join(ask.drop(columns="ask_volume"), how="inner").rename(columns={"bid_volume": "volume"})
    both = both[~both.index.duplicated()].sort_index()
    both.index.name = "ts"
    columns = ["bid_open", "bid_high", "bid_low", "bid_close", "ask_open", "ask_high", "ask_low", "ask_close", "volume"]
    OUT.parent.mkdir(exist_ok=True)
    both[columns].to_csv(OUT, float_format="%.5f", date_format="%Y-%m-%d %H:%M:%S+00")
    print(f"{len(both):,} minutes, {both.index[0]} -> {both.index[-1]} -> {OUT}")


if __name__ == "__main__":
    main()
