# RAG-Kart Codebase Map

| Path | Purpose | Notes |
|---|---|---|
| `services/api` | FastAPI control plane (`ragkart_api`) | `main.py` routes, `auth.py` bearer roles, `queueing.py` inline/RQ switch |
| `services/worker` | RQ worker + background jobs (`ragkart_worker`) | run `python -m ragkart_worker.worker`; skip with inline queue mode |
| `packages/domain` | ORM models, Pydantic schemas, enums, settings, hashing/ids | shared by API, worker, engine |
| `packages/engine` | Strategy DSL validation/normalization, split manifests, query execution pipeline | deterministic local-first engine |
| `packages/metrics` | Metric + penalty computation | per-query and aggregate metrics |
| `packages/league` | Cup scoring, handicap/normalization, leaderboards | accuracy/budget/speed/robustness cups |
| `packages/cli` | Typer CLI, `ragkart` entry point | strategy/dataset/race/leaderboard/replay/report; `--api-url` defaults to `http://localhost:8000` |
| `apps/ui` | React 18 + Vite + TS dashboard | race, leaderboard, replay, report views; `npm run dev` on 5173 |
| `infra/docker` | Docker Compose full stack | pgvector:pg16 :5432, redis:7 :6379, api :8000, worker, ui :5173 |
| `infra/db` | SQL migration | `0001_initial.sql` |
| `examples/strategies` | Sample strategy YAML | `baseline-hybrid.yaml` → `baseline-hybrid:1.0.0` |
| `examples/datasets` | Sample dataset | `demo.jsonl` (2 queries) |
| `docs` | Full technical spec | 00–14 specs, `15-agent-build-guide.md`, runbooks |
| `tests` | pytest suite | DSL validation, split determinism, API smoke e2e |

Depth capped at 2; leaf Python packages (`ragkart_*`) live one level under each `packages/` / `services/` dir.
