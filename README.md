# RAG Kart

RAG Kart is a retrieval strategy racing platform built from the docs specification in this repository.

## Components
- `services/api`: FastAPI control plane API.
- `services/worker`: RQ worker for race execution and report jobs.
- `packages/*`: domain, engine, metrics, league, CLI shared modules.
- `apps/ui`: React dashboard MVP.
- `infra/docker`: Docker stack and env defaults.

## Quickstart (Local)
1. Install Python 3.12+.
2. Install dependencies:
   - `pip install -e .[dev]`
3. Copy env file:
   - `copy .env.example .env`
4. Start API:
   - `uvicorn ragkart_api.main:app --reload --port 8000`
5. Start worker:
   - `python -m ragkart_worker.worker`
6. Run tests:
   - `pytest`

## Quickstart (Docker)
1. `docker compose -f infra/docker/docker-compose.yml up --build`
2. API: `http://localhost:8000`
3. UI: `http://localhost:5173`

## Default Auth Tokens
- Viewer: `viewer-token`
- Operator: `operator-token`
- Admin: `admin-token`

Send bearer token in `Authorization` header for all non-health API endpoints.