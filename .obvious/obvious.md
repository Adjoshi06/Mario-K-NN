# RAG-Kart — Agent Guidance

Retrieval-strategy racing platform: register strategy configs (DSL), run repeatable races on versioned datasets, compare leaderboard outcomes across cups, inspect replays, generate reports.

## Stack

- **API**: Python 3.12+, FastAPI, SQLAlchemy 2, Alembic. Serves `ragkart_api.main:app`.
- **Worker**: RQ worker (`python -m ragkart_worker.worker`) — optional; `RAGKART_QUEUE_MODE=inline` runs jobs in-process.
- **CLI**: Typer (`ragkart` entry point).
- **UI**: React 18 + Vite + TypeScript (`apps/ui`).
- **DB**: SQLite by default (local dev); Postgres + pgvector via `infra/docker/docker-compose.yml`.
- **Queue**: Redis/RQ for async mode; inline mode needs no Redis.

## Commands (run from repo root)

```bash
# Environment
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
cp .env.example .env

# Start API (port 8000 — confirmed from startup output)
.venv/bin/uvicorn ragkart_api.main:app --host 0.0.0.0 --port 8000

# Health
curl http://localhost:8000/api/v1/health/live    # {"status":"ok"}
curl http://localhost:8000/api/v1/health/ready   # {"status":"ready"}

# Tests (see Known quirks before running with .env present)
.venv/bin/python -m pytest
RAGKART_DATABASE_URL="sqlite:////tmp/ragkart-clean.sqlite3" .venv/bin/python -m pytest  # isolation-safe

# Lint / typecheck
.venv/bin/ruff check .
.venv/bin/mypy packages/domain/ragkart_domain

# UI
cd apps/ui && npm install && npm run build
cd apps/ui && npm run dev -- --host 0.0.0.0 --port 5173

# Full containerized stack (requires Docker — unavailable in current sandbox)
docker compose -f infra/docker/docker-compose.yml up --build
```

## Environment

`.env.example` documents everything. Key vars: `RAGKART_DATABASE_URL` (default `sqlite:///./ragkart.sqlite3`), `RAGKART_QUEUE_MODE` (`inline`|`rq`), `RAGKART_REDIS_URL`, `RAGKART_REPORTS_DIR`, `RAGKART_API_HOST/PORT`. No required secrets; default bearer tokens: `viewer-token`, `operator-token`, `admin-token` (viewer=read, operator=races/reports, admin=strategy/dataset registration).

## Codebase Map

See [codebase-map.md](./codebase-map.md). Summary: `services/` (API + worker), `packages/` (domain, engine, metrics, league, cli), `apps/ui` (dashboard), `infra/` (compose + SQL migration), `examples/` (sample strategy + dataset), `docs/` (16 spec docs), `tests/`.

## Primary user flow (verified end-to-end)

1. `ragkart strategy validate examples/strategies/baseline-hybrid.yaml --profile viewer`
2. `ragkart strategy register ... --profile admin` → `baseline-hybrid:1.0.0`
3. `ragkart dataset register --file examples/datasets/demo.jsonl --name demo-dataset --owner qa --version-label 2026-02-11 --classification internal --profile admin` → copy `dataset_version_id`
4. `ragkart race start --dataset-version-id <ID> --strategy-version-id baseline-hybrid:1.0.0 --seed 42 --profile operator`
5. `ragkart leaderboard show --race-id <RACE_ID> --cup accuracy` / `ragkart replay show --race-id <RACE_ID>` / `ragkart report generate --race-id <RACE_ID> --profile operator`

CLI defaults to `http://localhost:8000`. REST surface under `/api/v1` (health, strategies, datasets, splits, races, metrics, leaderboard, replays, reports); all non-health endpoints require bearer token. UI dev: set API URL `http://localhost:8000` + a default token in the dashboard.

## Local Verification Summary

Snapshot run 2026-09-24 (`dev_stack_healthy: true`):

- API up on :8000; both health endpoints `ok`/`ready`.
- Full flow exercised: strategy registered (`baseline-hybrid:1.0.0`), dataset registered (`01M3ADRHFCQY4TYJHT1KT51A3R`), race `01M3ADRTH7G6TM4H94CK9WZVKS` completed, leaderboard + replay read, report artifact `01M3ADS7RNEY5EF41JJ9Q32QWA` generated (`completed`).
- API CRUD: `GET /api/v1/strategies` (Bearer admin-token) → 200 with the registered strategy; missing token → 401.
- `pytest`: **4 passed** against a clean DB.
- `mypy packages/domain/ragkart_domain`: no issues. `vite build`: success.
- `ruff check .`: 189 pre-existing errors repo-wide (existing lint debt; no CI config in repo).

## Known quirks

- `tests/conftest.py` sets `RAGKART_DATABASE_URL` in a fixture, but the domain engine singleton can bind earlier from the repo-root `.env` — running pytest with the server's DB present makes the API smoke test 409 on already-registered data. Point `RAGKART_DATABASE_URL` at a fresh file when running tests.
- Engine is deterministic/local-first (simulated retrieval/generation) — no external LLM/API keys needed.
- Docker is not installed in the current sandbox; local dev uses SQLite + inline queue mode. Compose stack (Postgres/pgvector, Redis, API, worker, UI on 5432/6379/8000/5173) is the documented containerized path.

## Sandbox snapshot

- Snapshot ID: `2o01n7gb2z1r5qq7q9y3:default`
- Captured: 2026-09-24T19:21:40.072Z (sandbox `ijhecr9fk68ip1k3lfmnh`)
- State: venv installed, API running on :8000, UI node_modules installed, `.env` present.
