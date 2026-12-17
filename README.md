# Satellite Telemetry API

REST API for storing and querying satellite telemetry. FastAPI + SQLite.

## Running locally

Needs Python 3.12+.

With [uv](https://docs.astral.sh/uv/):

```bash
uv sync
uv run uvicorn app.main:app --reload
```

Or with pip:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs on http://localhost:8000, with Swagger docs at http://localhost:8000/docs.

Environment variables (optional):

| Variable | Default | |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./telemetry.db` | Where data is stored |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Origins allowed to call the API, as a JSON list |

## Endpoints

| Method | Path | | Success |
|---|---|---|---|
| `GET` | `/telemetry` | All entries, newest first. Optional `satelliteId` and `status` filters | 200 |
| `POST` | `/telemetry` | Add an entry | 201 |
| `GET` | `/health` | Health check | 200 |

Bad input gets a `422` whose `detail` list says which field is wrong.

```bash
curl -X POST http://localhost:8000/telemetry \
  -H "Content-Type: application/json" \
  -d '{"satelliteId":"SAT-001","timestamp":"2026-12-16T10:00:00Z","altitude":550.2,"velocity":7.6,"status":"healthy"}'

curl "http://localhost:8000/telemetry?satelliteId=SAT-001&status=healthy"
```

## Layout

```
app/
  main.py               app setup, CORS, routes
  config.py             settings from env vars
  db.py                 engine and per-request sessions
  models.py             the telemetry table
  schemas.py            request/response models and validation
  repository.py         database queries
  routers/telemetry.py  endpoints
```

## Approach

<!-- TODO (Caleb): a few sentences, in your own words, on how you structured this and why. -->

## Assumptions

- Health status is one of `healthy`, `warning`, `critical`. Matching is case-insensitive and values are stored lowercase.
- Timestamps must be ISO 8601 strings with a timezone (`Z` or an offset like `+02:00`); without one the time is ambiguous, so it's rejected. Everything is stored and returned in UTC.
- Altitude (km) and velocity (km/s) must be finite numbers greater than 0.
- Satellite IDs are 1–64 letters, digits, `-` or `_`. The `satelliteId` filter is an exact, case-sensitive match.
- IDs are integers assigned by the server.
- Data lives in a SQLite file, so it survives restarts.
- No auth, and no limits on future timestamps or duplicate readings.
