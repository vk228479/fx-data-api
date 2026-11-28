-- Runs once, the first time the database starts (an empty pgdata volume).

-- One row per minute of GBP/USD from Dukascopy: the bid and ask candles for that minute.
-- ts is the START of the minute, in UTC (timestamptz = "timestamp with time zone").
CREATE TABLE gbpusd_1min (
    ts        timestamptz PRIMARY KEY,    -- primary key: unique, and indexed automatically
    bid_open  numeric(10, 5) NOT NULL,    -- numeric(10, 5): exact decimals, 5 after the point (1.32150)
    bid_high  numeric(10, 5) NOT NULL,
    bid_low   numeric(10, 5) NOT NULL,
    bid_close numeric(10, 5) NOT NULL,
    ask_open  numeric(10, 5) NOT NULL,
    ask_high  numeric(10, 5) NOT NULL,
    ask_low   numeric(10, 5) NOT NULL,
    ask_close numeric(10, 5) NOT NULL,
    volume    real                        -- Dukascopy tick volume for the minute
);

COMMENT ON TABLE gbpusd_1min IS 'GBP/USD 1-minute bid/ask candles from Dukascopy, ts = minute start (UTC)';
