# API Specification

## Purpose
Define the HTTP API contracts for strategy management, race orchestration, leaderboard access, replay diagnostics, and report exports.

## API Conventions
- Base path: `/api/v1`.
- Content type: JSON.
- Time format: UTC ISO 8601.
- Authentication: bearer token (internal service or user token).
- Correlation header: `X-Request-ID` accepted and echoed.

## Common Response Envelope
| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `request_id` | String | Yes | Correlation identifier |
| `status` | String | Yes | `success` or `error` |
| `data` | Object | Conditional | Present for successful responses |
| `errors` | Array | Conditional | Present for error responses |
| `warnings` | Array | No | Non-blocking warnings |
| `timestamp` | String | Yes | Response time |

## Error Model
| Field | Type | Description |
| --- | --- | --- |
| `code` | String | Stable machine-readable error code |
| `message` | String | Human-readable summary |
| `field` | String | Optional field path for validation errors |
| `retryable` | Boolean | Indicates transient failure possibility |

## Auth and Authorization
- v1 assumes internal trusted users with role claims in token.
- Required roles:
  - `viewer`: read endpoints.
  - `operator`: create races, generate reports.
  - `admin`: register datasets/strategies with override policies.

## Strategy Endpoints
### `POST /strategies/validate`
Validate one strategy payload without persistence.

Request:
- strategy payload and optional strict mode.

Response `200`:
- validation status, normalized preview, errors/warnings list.

### `POST /strategies`
Register strategy version(s).

Response `201`:
- registered version IDs and config hashes.

### `GET /strategies`
List strategy versions with filters (`strategy_id`, `owner`, `tag`, `limit`, `cursor`).

### `GET /strategies/{strategy_version_id}`
Return full normalized strategy specification and metadata.

## Dataset Endpoints
### `POST /datasets`
Register new dataset version.

### `GET /datasets`
List datasets and versions.

### `GET /datasets/{dataset_version_id}`
Get dataset version metadata, track summary, and content hash.

### `POST /datasets/{dataset_version_id}/splits`
Create deterministic split manifest for a seed and split config.

### `GET /splits/{split_manifest_id}`
Fetch split manifest metadata and hash.

## Race Endpoints
### `POST /races`
Create race and enqueue execution.

Required request fields:
1. `dataset_version_id`
2. `strategy_version_ids`
3. either `split_manifest_id` or split generation config
4. `seed`

Optional:
- cup policy overrides
- caps and enforcement mode
- robustness track toggle

Response `202`:
- `race_id`, initial status, queued work summary.

### `GET /races`
List races with filters (`status`, `dataset_version_id`, date window, owner, cursor).

### `GET /races/{race_id}`
Return race metadata, status, progress counters, and strategy entry statuses.

### `POST /races/{race_id}/cancel`
Request cancellation.

Response `202` for accepted cancellation; `409` if terminal.

## Metrics and Leaderboard Endpoints
### `GET /races/{race_id}/metrics`
Return aggregate metrics by scope with optional filters (`scope_type`, `strategy_version_id`, `track_name`).

### `GET /races/{race_id}/leaderboard`
Query parameters:
- `cup` (required)
- `eligible_only` (optional)
- `top_n` (optional)

Response:
- ordered standings with score components, penalties, handicap, and tie-break diagnostics.

## Replay Endpoints
### `GET /races/{race_id}/replays`
List replay entries with filters (`strategy_version_id`, `track_name`, failure_only, cursor).

### `GET /races/{race_id}/replays/{query_run_id}`
Return full replay projection:
1. query and gold references;
2. rewritten query variants;
3. retrieval and reranker outputs;
4. generated answer, citations, abstention decision;
5. metric outcomes and penalty flags.

## Report Endpoints
### `POST /races/{race_id}/reports`
Request report generation.

### `GET /races/{race_id}/reports`
List report artifacts.

### `GET /reports/{report_artifact_id}`
Return report metadata and download references.

## Health and Admin Endpoints
### `GET /health/live`
Liveness probe for container orchestration.

### `GET /health/ready`
Readiness probe verifying DB, queue, and provider adapter baseline checks.

## Pagination and Filtering Contract
- Cursor-based pagination for list endpoints.
- Stable default sort: descending creation timestamp, secondary key by ID.
- Response includes `next_cursor` when additional pages exist.

## Idempotency Contract
- Clients may send `Idempotency-Key` header for `POST /races` and `POST /races/{race_id}/reports`.
- Server stores key with request hash for a configurable window.

## Status Codes
| Code | Meaning |
| --- | --- |
| 200 | Successful read or validation |
| 201 | Resource created synchronously |
| 202 | Async work accepted |
| 400 | Invalid request payload |
| 401 | Missing/invalid auth |
| 403 | Insufficient role |
| 404 | Resource not found |
| 409 | Conflict with current state |
| 422 | Semantic validation error |
| 429 | Rate limit exceeded |
| 500 | Internal error |
| 503 | Dependency unavailable |

## API Versioning Policy
- URL-path versioning (`/api/v1`).
- Backward-compatible additions allowed in minor releases.
- Breaking changes require `/api/v2`.

