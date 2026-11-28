# fx-data-api

A small REST API over GBP/USD 1-minute bid/ask prices stored in PostgreSQL - built to learn SQL, FastAPI,
Docker and a dev → uat → prod CI/CD pipeline with GitHub Actions.

| Part | What it is |
|---|---|
| `docker-compose.yml`, `schema.sql` | PostgreSQL 16 in Docker (reachable only from this PC) and the `gbpusd_1min` table |
| `api/main.py` | FastAPI: `/health`, `/prices?start=&end=`, `/days/{day}`. Query parameters only - no SQL injection |
| `api/test_api.py` | Tests against a real database (skipped when none is running) |
| `api/seed.py` | Creates the table and fills one day with **made-up** prices (used by CI) |
| `scripts/export_dukascopy.py` | Loads your own downloaded Dukascopy data into the database |
| `.github/workflows/pipeline.yml` | Lint + tests on a throwaway Postgres, then dev → uat → prod (prod needs approval) |

## Run it locally

```powershell
docker compose up -d                              # PostgreSQL
pip install -r api/requirements.txt
python api/seed.py                                # one made-up day (or load real data, below)
cd api; uvicorn main:app --reload                 # http://127.0.0.1:8000/docs
```

Real data: download GBP/USD 1-minute candles yourself (e.g. from Dukascopy, subject to their terms) as Parquet
`BID/` and `ASK/` folders, then `python scripts/export_dukascopy.py` and the `\copy` command in that script.
No market data is published in this repository.

## Pipeline

```
push to main → lint + tests (throwaway PostgreSQL) → dev → uat → [approval] → prod
```

The deploy jobs are practice steps: they show the environment's settings (`API_URL` variable, `DATABASE_URL` secret,
different per environment) rather than deploying to real servers.
