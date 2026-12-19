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

With Docker:

```bash
docker build -t satellite-telemetry-api .
docker run -p 8000:8000 satellite-telemetry-api
```

Environment variables (optional):

| Variable | Default | |
|---|---|---|
| `DATABASE_URL` | `sqlite://` | Where data is stored (in memory by default; e.g. `sqlite:///./telemetry.db` for a file) |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Origins allowed to call the API, as a JSON list |

## Tests

```bash
uv run pytest            # with pip: pip install pytest httpx2 && pytest
```

Each test gets its own in-memory database.

## Endpoints

| Method | Path | | Success |
|---|---|---|---|
| `GET` | `/telemetry` | All entries, newest first. Optional `satelliteId` and `status` filters | 200 |
| `POST` | `/telemetry` | Add an entry | 201 |
| `GET` | `/telemetry/{id}` | One entry, or 404 | 200 |
| `DELETE` | `/telemetry/{id}` | Delete an entry, or 404 | 204 |
| `GET` | `/health` | Health check | 200 |

Bad input gets a `422` whose `detail` list says which field is wrong.

```bash
curl -X POST http://localhost:8000/telemetry \
  -H "Content-Type: application/json" \
  -d '{"satelliteId":"SAT-001","timestamp":"2026-12-16T10:00:00Z","altitude":550.2,"velocity":7.6,"status":"healthy"}'

curl "http://localhost:8000/telemetry?satelliteId=SAT-001&status=healthy"

curl http://localhost:8000/telemetry/1
curl -X DELETE http://localhost:8000/telemetry/1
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
tests/
```

## Approach

Kept the API split into thin HTTP routes (`routers/telemetry.py`), Pydantic validation (`schemas.py`), and SQLAlchemy queries (`repository.py`) so each layer is straightforward to test in isolation. Validation is strict at the boundary (timezone-aware ISO 8601 timestamps normalized to UTC, positive non-boolean numbers, and a fixed set of health statuses) so bad telemetry fails fast with clear 422 errors.

## Assumptions

- Health status is one of `healthy`, `warning`, `critical`. Matching is case-insensitive and values are stored lowercase.
- Timestamps must be ISO 8601 strings with a timezone (`Z` or an offset like `+02:00`); without one the time is ambiguous, so it's rejected. Unix timestamps are rejected too. Everything is stored and returned in UTC.
- Altitude (km) and velocity (km/s) must be actual JSON numbers greater than 0. Strings like `"550"` and booleans are rejected.
- Satellite IDs are 1–64 letters, digits, `-` or `_`. The `satelliteId` filter is an exact match that ignores case, so `sat-1` finds `SAT-1`. A blank filter (`?satelliteId=`) is treated as no filter.
- IDs are integers assigned by the server. Unknown fields in a POST body, including `id`, are rejected rather than silently dropped.
- Deletes are permanent, and a deleted entry's ID is never given to a new one, so an old link can't quietly point at a different reading.
- Data lives in in-memory SQLite, as the brief asks, so it's lost when the server restarts.
- No auth, and no limits on future timestamps or duplicate readings.
