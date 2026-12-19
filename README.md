# Satellite Telemetry API

REST API for storing and querying satellite telemetry, built with FastAPI and SQLite. The React dashboard that uses it is at https://github.com/ChipDale729/satellite-telemetry-dashboard.

Live demo: https://satellite-telemetry-dashboard-pi.vercel.app (API: https://satellite-telemetry-api.onrender.com). It's a free tier API, so the first request may take some time.

## Running locally

Requires Python 3.12+.

```bash
pip install uv
uv sync
uv run uvicorn app.main:app --reload
```

The API runs on http://localhost:8000 (Swagger docs at http://localhost:8000/docs). Data lives in memory, so a restart wipes it. An empty database is filled with 60 demo readings at startup.

With Docker:

```bash
docker build -t satellite-telemetry-api .
docker run -p 8000:8000 satellite-telemetry-api
```

Optional environment variables:

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite://` | Database connection string (in-memory by default) |
| `SEED_DEMO_DATA` | `true` | Fill an empty database with 60 demo readings at startup |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Allowed CORS origins (JSON list) |

## Tests

```bash
uv run pytest
```

Tests run against their own isolated in-memory SQLite database.

## Endpoints

| Method | Path | Description | Success |
|---|---|---|---|
| `GET` | `/telemetry` | Paginated entries, newest first. Optional `satelliteId`, `status`, `sortBy` (`timestamp`, `altitude`, `velocity`), `order` (`asc`, `desc`), `limit` (1–100; omit it to get every row), `offset` | 200 |
| `POST` | `/telemetry` | Add a telemetry entry | 201 |
| `GET` | `/telemetry/{id}` | Get a single entry (or 404) | 200 |
| `DELETE` | `/telemetry/{id}` | Delete an entry (or 404) | 204 |
| `GET` | `/health` | Health check | 200 |

Invalid inputs return `422` with field-level `detail` errors.

```bash
curl -X POST http://localhost:8000/telemetry \
  -H "Content-Type: application/json" \
  -d '{"satelliteId":"SAT-001","timestamp":"2026-12-16T10:00:00Z","altitude":550.2,"velocity":7.6,"status":"healthy"}'

curl "http://localhost:8000/telemetry?satelliteId=SAT-001&status=healthy"

# second page of 20, highest altitude first
curl "http://localhost:8000/telemetry?sortBy=altitude&order=desc&limit=20&offset=20"

curl http://localhost:8000/telemetry/1
curl -X DELETE http://localhost:8000/telemetry/1
```

## Layout

```
app/
  main.py               app setup, CORS, routes
  config.py             settings from env vars
  db.py                 engine and per-request sessions
  models.py             telemetry table
  schemas.py            request/response models and validation
  repository.py         database queries
  routers/telemetry.py  endpoints
tests/
```
