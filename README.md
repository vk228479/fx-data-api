# fx-data-api

A small REST API over GBP/USD 1-minute bid/ask prices stored in PostgreSQL - built to learn SQL, FastAPI,
database migrations, Docker and a dev → uat → prod CI/CD pipeline with GitHub Actions.

| Part | What it is |
|---|---|
| `docker-compose.yml` | PostgreSQL 16 in Docker (reachable only from this PC) |
| `migrations/`, `alembic.ini` | **Alembic** migrations: the database structure as numbered, reversible steps |
| `api/main.py` | FastAPI: `/health`, `/prices?start=&end=`, `/days/{day}`. Query parameters only - no SQL injection |
| `api/test_api.py` | Tests against a real database (skipped when none is running) |
| `api/seed.py` | Fills one day with **made-up** prices (used by CI) |
| `scripts/export_dukascopy.py` | Loads your own downloaded Dukascopy data into the database |
| `.github/workflows/pipeline.yml` | Lint, migrations (up, down, up), tests on a throwaway Postgres, then dev → uat → prod (prod needs approval) |

## Run it locally

```powershell
docker compose up -d                              # PostgreSQL
pip install -r api/requirements.txt
alembic upgrade head                              # create / update the tables
python api/seed.py                                # one made-up day (or load real data, below)
cd api; uvicorn main:app --reload                 # http://127.0.0.1:8000/docs
```

Real data: download GBP/USD 1-minute candles yourself (e.g. from Dukascopy, subject to their terms) as Parquet
`BID/` and `ASK/` folders, then `python scripts/export_dukascopy.py` and the `\copy` command in that script.
No market data is published in this repository.

## Migrations

| Migration | Change |
|---|---|
| `0001_create_gbpusd_1min` | the `gbpusd_1min` table |
| `0002_add_source_column` | a `source` column (default `dukascopy`) - existing rows keep working |

```powershell
alembic current                 # which migration this database is on
alembic upgrade head            # apply the missing ones
alembic downgrade -1            # undo the last one
alembic revision -m "add x"     # start a new one in migrations/versions/
```

A database whose table was created before migrations existed: `alembic stamp 0001`, then `alembic upgrade head`.

## Pipeline

```
push to main → lint → migrations up/down/up → tests (throwaway PostgreSQL) → dev → uat → [approval] → prod
```

The deploy jobs are practice steps: they show what a real deploy would do (run `alembic upgrade head` against that
environment's database) and its settings (`API_URL` variable, `DATABASE_URL` secret, different per environment)
rather than deploying to real servers.
