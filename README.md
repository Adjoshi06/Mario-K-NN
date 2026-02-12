# RAG Kart

RAG Kart is a retrieval-strategy racing platform. It lets you register strategy configs, run repeatable races on versioned datasets, compare leaderboard outcomes across cups (accuracy, budget, speed, robustness), inspect per-query replays, and generate reports.

## What Is Implemented

- FastAPI control plane with role-based auth and idempotent race/report creation.
- Strategy DSL validation + normalization with stable `strategy_version_id` and config hash.
- Dataset versioning and deterministic split manifests.
- Race execution pipeline with per-query traces and metrics.
- Cup scoring and leaderboard generation.
- Report artifact generation (`.md` and `.json`).
- CLI (`ragkart`) for common workflows.
- React dashboard MVP for race, leaderboard, replay, and report views.

Note: the current engine implementation is deterministic and local-first (simulated retrieval/generation flow for repeatability), which is useful for testing and platform integration.

## Repository Layout

- `services/api`: FastAPI app (`ragkart_api`).
- `services/worker`: RQ worker and background jobs (`ragkart_worker`).
- `packages/domain`: ORM models, schemas, enums, settings.
- `packages/engine`: strategy DSL, split generation, query execution pipeline.
- `packages/metrics`: metric and penalty computation.
- `packages/league`: cup scoring and leaderboard logic.
- `packages/cli`: Typer-based CLI (`ragkart`).
- `apps/ui`: React + Vite dashboard.
- `examples`: sample strategy and dataset files.
- `infra/docker`: local Docker Compose stack.
- `docs`: full technical spec and implementation roadmap.

## Prerequisites

- Python `3.12+`
- Node.js `20+` (only required for local UI development)
- Docker (optional, for full containerized stack)

## Configuration

Copy the environment template:

- PowerShell: `Copy-Item .env.example .env`
- Bash: `cp .env.example .env`

Important defaults from `.env.example`:

- `RAGKART_DATABASE_URL=sqlite:///./ragkart.sqlite3`
- `RAGKART_QUEUE_MODE=inline` (jobs execute inline; worker not required)
- `RAGKART_REDIS_URL=redis://localhost:6379/0`
- `RAGKART_REPORTS_DIR=artifacts/reports`

## Quickstart (Local, Fastest Path)

1. Install project dependencies:

```bash
pip install -e ".[dev]"
```

2. Create `.env` from `.env.example`.

3. Start the API:

```bash
uvicorn ragkart_api.main:app --reload --host 0.0.0.0 --port 8000
```

4. Verify health:

```bash
curl http://localhost:8000/api/v1/health/live
curl http://localhost:8000/api/v1/health/ready
```

With `RAGKART_QUEUE_MODE=inline`, race/report jobs run in-process with the API.

## Async Worker Mode (RQ + Redis)

Use this when you want background job processing similar to deployment.

1. Set `RAGKART_QUEUE_MODE=rq` (in `.env` or shell).
2. Ensure Redis is running on `RAGKART_REDIS_URL`.
3. Start API and worker in separate terminals:

```bash
uvicorn ragkart_api.main:app --reload --host 0.0.0.0 --port 8000
python -m ragkart_worker.worker
```

## Quickstart (Docker Compose)

Start full stack (Postgres + Redis + API + worker + UI):

```bash
docker compose -f infra/docker/docker-compose.yml up --build
```

Endpoints:

- API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- UI: `http://localhost:5173`

Stop:

```bash
docker compose -f infra/docker/docker-compose.yml down
```

## Auth and Roles

All non-health endpoints require `Authorization: Bearer <token>`.

Default tokens:

- Viewer: `viewer-token`
- Operator: `operator-token`
- Admin: `admin-token`

Role usage:

- `viewer`: read/list endpoints
- `operator`: race start/cancel, report generation
- `admin`: strategy and dataset registration

## Run a First Race (CLI)

Use the sample assets in `examples/`.

1. Validate and register a strategy:

```bash
ragkart strategy validate examples/strategies/baseline-hybrid.yaml --profile viewer
ragkart strategy register examples/strategies/baseline-hybrid.yaml --profile admin
```

For the sample strategy, `strategy_version_id` is `baseline-hybrid:1.0.0`.

2. Register sample dataset:

```bash
ragkart dataset register --file examples/datasets/demo.jsonl --name demo-dataset --owner qa --version-label 2026-02-11 --classification internal --profile admin
```

Copy the `dataset_version_id` from command output.

3. Start race:

```bash
ragkart race start --dataset-version-id <DATASET_VERSION_ID> --strategy-version-id baseline-hybrid:1.0.0 --seed 42 --profile operator
```

4. Inspect race results:

```bash
ragkart race list
ragkart race status <RACE_ID>
ragkart leaderboard show --race-id <RACE_ID> --cup accuracy
ragkart replay show --race-id <RACE_ID>
ragkart report generate --race-id <RACE_ID> --profile operator
ragkart report list --race-id <RACE_ID>
```

Reports are written to `RAGKART_REPORTS_DIR` (default: `artifacts/reports`).

## UI Development

From `apps/ui`:

```bash
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

In the UI, set:

- API URL: `http://localhost:8000`
- Bearer token: one of the default tokens above

## Testing

Run test suite:

```bash
pytest
```

Current tests include:

- strategy DSL validation/defaulting behavior
- split determinism
- end-to-end API smoke flow

## Documentation

See `docs/README.md` for the full technical spec index.

Useful starting points:

- `docs/01-system-architecture.md`
- `docs/08-api-spec.md`
- `docs/13-testing-and-acceptance.md`
- `docs/15-agent-build-guide.md`
