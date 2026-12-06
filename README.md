# ShopPulse

A sales-analytics data product: it ingests messy order data, validates every row, serves business metrics over a secured API, and answers plain-English questions with AI-generated, read-only SQL.

![CI](https://github.com/prabhatscit/shoppulse/actions/workflows/ci.yml/badge.svg)

## Architecture

```
orders.csv --> ingest (validate) --> Postgres / SQLite --> FastAPI --> clients
                   |                                         |
              rejected.csv                         /ask --> Claude --> guarded SQL
```

| Component | Tech | Why |
| --- | --- | --- |
| Ingestion | Python, csv, SQLAlchemy | Row-level validation, idempotent re-runs, one transaction |
| Storage | SQLite (local), Postgres (Docker/cloud) | Same code via `DATABASE_URL` |
| API | FastAPI | Typed, auto-documented at `/docs`, API-key auth |
| AI | Claude API | Text-to-SQL with 4 layers of guardrails |
| Packaging | Docker multi-stage, non-root | Small, secure, identical everywhere |
| CI/CD | GitHub Actions, GHCR | Lint + tests on every PR, image on every merge |
| HTTPS | Caddy | Automatic Let's Encrypt certificates |

## Quick start (local)

```bash
make install && source .venv/bin/activate
make data       # 10,000 orders with ~5% deliberately bad rows
make ingest     # loads ~9,500, rejects ~500 into data/rejected.csv
export SHOPPULSE_API_KEY=dev-key
make run        # http://localhost:8000/docs
```

```bash
curl localhost:8000/health
curl -H "X-API-Key: dev-key" "localhost:8000/metrics/revenue?start=2026-07-01&end=2026-07-31"
curl -H "X-API-Key: dev-key" "localhost:8000/metrics/top-products?limit=5"
```

## Quick start (Docker)

```bash
cp .env.example .env    # set POSTGRES_PASSWORD and SHOPPULSE_API_KEY
make up                 # Postgres + one-off ingest job + API
make logs
```

## API

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | none | Liveness + DB check |
| GET | `/metrics/revenue?start=&end=` | API key | Orders and revenue in a date range |
| GET | `/metrics/top-products?limit=` | API key | Products ranked by revenue |
| POST | `/ask` `{"question": "..."}` | API key | Plain-English question -> SQL -> rows |

## Data validation rules

Rows are rejected (with a reason) for: missing fields, invalid or future dates, non-numeric or non-positive quantity, non-positive price. Re-running ingestion skips existing `order_id`s, so it never duplicates data.

## AI safety: defence in depth

1. System prompt allows only one SELECT.
2. `validate_sql` rejects multiple statements and write/DDL keywords, and enforces a row limit.
3. Queries run in a read-only transaction (Postgres also gets a 5-second timeout).
4. Production uses a read-only database user.

A prompt such as "delete all orders" cannot change data; this is covered by tests.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///data/shoppulse.db` | Database connection |
| `SHOPPULSE_API_KEY` | `dev-key-change-me` | Required header `X-API-Key` |
| `ANTHROPIC_API_KEY` | empty | Enables `/ask` |
| `ASK_DATABASE_URL` | empty (uses `DATABASE_URL`) | Read-only DB credentials for `/ask` |
| `SHOPPULSE_LLM_MODEL` | `claude-sonnet-5-5` | Model for `/ask` |
| `SHOPPULSE_LOG_LEVEL` | `INFO` | Logging detail |

## Development

```bash
make check   # lint + format check + 29 tests (what CI runs)
make help    # all commands
```

## Releases

| Version | Milestone |
| --- | --- |
| v0.1.0 | Validated ingestion into SQLite |
| v0.2.0 | Metrics API with API-key auth |
| v0.3.0 | Docker + Postgres + Compose |
| v0.4.0 | CI/CD with GitHub Actions |
| v1.0.0 | Live on a cloud server with HTTPS |
| v2.0.0 | "Ask your data" with AI guardrails |
