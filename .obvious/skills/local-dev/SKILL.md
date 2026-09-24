---
name: local-dev
description: Proven procedure for bringing RAG-Kart local dev up from a fresh checkout (validated 2026-09-24).
---

# Local Dev — RAG-Kart

Validated on 2026-09-24 in sandbox `ijhecr9fk68ip1k3lfmnh`. Total bring-up: ~1 minute.

## 1. Toolchain check

- Python >= 3.12 (`python3 --version`) — sandbox had 3.13.14
- Node >= 20 (only for `apps/ui`) — sandbox had 20.20.2
- Docker optional; **absent in the sandbox**. Use the local fastest path (SQLite + inline queue).

## 2. Install

```bash
cp .env.example .env
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

No secrets required. `.env.example` defaults are sufficient (`RAGKART_QUEUE_MODE=inline`, `RAGKART_DATABASE_URL=sqlite:///./ragkart.sqlite3`).

## 3. Start API

```bash
tmux new-session -d -s ragkart ".venv/bin/uvicorn ragkart_api.main:app --host 0.0.0.0 --port 8000 > /tmp/ragkart-api.log 2>&1"
```

- Port 8000 confirmed from startup log (`Uvicorn running on http://0.0.0.0:8000`).
- No leftover lock files; `ragkart.sqlite3` auto-creates on first request.
- Health: `curl :8000/api/v1/health/live` → `{"status":"ok"}`; `/ready` → `{"status":"ready"}`.

## 4. Verify primary flow (CLI → API)

```bash
.venv/bin/ragkart strategy validate examples/strategies/baseline-hybrid.yaml --profile viewer
.venv/bin/ragkart strategy register examples/strategies/baseline-hybrid.yaml --profile admin
.venv/bin/ragkart dataset register --file examples/datasets/demo.jsonl --name demo-dataset \
  --owner qa --version-label 2026-02-11 --classification internal --profile admin
.venv/bin/ragkart race start --dataset-version-id <DATASET_VERSION_ID> \
  --strategy-version-id baseline-hybrid:1.0.0 --seed 42 --profile operator
.venv/bin/ragkart leaderboard show --race-id <RACE_ID> --cup accuracy
.venv/bin/ragkart replay show --race-id <RACE_ID>
.venv/bin/ragkart report generate --race-id <RACE_ID> --profile operator
```

Race goes to `completed` within ~2 s (inline queue). Tokens: viewer/operator/admin as `--profile`; API bearer values are in `.env.example`.

## 5. Evidence commands

```bash
RAGKART_DATABASE_URL="sqlite:////tmp/ragkart-clean.sqlite3" .venv/bin/python -m pytest   # 4 passed
.venv/bin/mypy packages/domain/ragkart_domain                                            # clean
.venv/bin/ruff check .                                                                   # 189 pre-existing errors
(cd apps/ui && npm install && npm run build)                                             # vite build ok
```

## Pitfalls

- **pytest vs running server**: keep the server's `ragkart.sqlite3` out of the test run — the smoke test re-registers `baseline-hybrid` and 409s if the data already exists. Override `RAGKART_DATABASE_URL` to a fresh path (env var beats `.env`).
- **ruff**: repo-wide failures are pre-existing debt; don't let a failing full-repo `ruff check` block an unrelated change — scope lint to touched files.
- **Docker compose** (`infra/docker/docker-compose.yml`) expects Postgres on 5432 and Redis on 6379; only needed for containerized/async-rq mode.
