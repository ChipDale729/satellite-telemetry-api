# Satellite Telemetry API

REST API for storing and querying satellite telemetry, built with FastAPI and SQLite.

## Running locally

Requires Python 3.12+.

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

The API runs on http://localhost:8000 (Swagger docs at http://localhost:8000/docs).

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
uv run pytest            # with pip: pip install pytest httpx2 && pytest
```

Tests run against their own isolated in-memory SQLite database.

## Approach

I split the backend into three layers: HTTP routes (`routers/telemetry.py`), Pydantic validation (`schemas.py`), and SQLAlchemy queries (`repository.py`) so that the route handlers are simple and each piece is easy to test.

Design decisions:

- **SQLite vs. array**: An in-memory array uses less memory and has faster writes, but indexing, filtering, and sorting multiple keys would mean maintaining custom index structures. In-memory SQLite lets us use indexes and SQL queries out of the box. I also considered file-backed SQLite for persistence and crash recovery, but went with in-memory SQLite to follow the prompt's in-memory database requirement.
- **Integer IDs vs. UUIDs**: Since the API is only writing to one database, I chose to go with integer IDs because they are easier to read and debug. I enabled `sqlite_autoincrement` so deleted IDs aren't reused. If we scaled horizontally across multiple databases, I would switch to UUIDs to avoid generating rows with the same id.
- **Chunked vs. full dataset**: `GET /telemetry` returns every row by default, as the brief asks, but takes `limit`/`offset` so the dashboard can load one page at a time and stay fast as the data grows. The downside is that a client that omits `limit` gets the whole table in one response.
- **Limit/offset pagination vs. cursor**: `GET /telemetry` returns `{ "items": [...], "total": n }` so the dashboard can show "Page X of Y" and sort by columns like `altitude` or `velocity`. The downside is that rows can shift between pages if entries are added or deleted while someone is browsing. Cursor pagination would prevent that drift so rows aren't constantly pushed further back as you read. I went with offset because it makes jumping to any page easy, whereas cursors would be more complicated and need next and previous.
- **Rejecting vs. fixing bad input**: Pydantic would accept `"550"` as a number, drop unknown fields, and allow timestamps without a timezone. I reject all three with a 422 so client bugs show up instead of saving wrong data. The downside is that if satellites send new telemetry fields such as temperature, the API would reject them until the API is updated.
- **UTC vs. original offset**: Timestamps are converted to UTC before storing, so sorting and filtering work across time zones. SQLite has no timezone type, so timezone offsets would not sort correctly.

## Assumptions

- Health status can only be `healthy`, `warning`, or `critical`
- Timestamps must include a timezone. Naive timestamps and Unix numbers are rejected.
- Altitude is in km and velocity is in km/s.
- Satellite IDs are 1–64 characters (`A-Z`, `a-z`, `0-9`, `-`, `_`). Filtering by `satelliteId` is an exact, case-insensitive match, and an empty query param (`?satelliteId=`) is treated as no filter.
- `GET /telemetry` always returns `{ "items": [...], "total": n }` rather than a bare list, so paged and unpaged responses have the same shape.
- Data lives in memory, so a restart wipes it. On startup an empty database gets 60 demo readings (5 satellites over the last day) so the dashboard has something to show; set `SEED_DEMO_DATA=false` to start empty.
- IDs are assigned by the server, and deletes are permanent.

## Future extensions

- **Auth & rate limiting**: Add authentication (API keys or JWTs) for ground stations/operators and rate limiting on writes.
- **Timestamp & duplicate checks**: Deduplicate `(satelliteId, timestamp)` pairs on retries and reject or flag timestamps in the future.
- **Cursor pagination & live updates**: Switch `GET /telemetry` to cursor pagination and add an SSE stream if the UI needs real-time telemetry updates.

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
