# RAG Kart System Architecture

## Purpose
Define the runtime architecture and component boundaries for an implementation that supports deterministic races, leaderboard computation, and query replay diagnostics.

## Architectural Style
- Modular monolith by default, split into logical services behind clear interfaces.
- API-first boundaries so components can be extracted into independent services later.
- Event-aware processing model: synchronous control plane, asynchronous race execution plane.

## Deployment Topology (Single Host Docker)
| Container | Responsibility | Protocols |
| --- | --- | --- |
| `ragkart-api` | FastAPI service exposing public HTTP API and CLI backend endpoints | HTTP |
| `ragkart-worker` | Background execution of races and report generation | Queue + DB |
| `ragkart-ui` | Web dashboard for leaderboard and replay | HTTP to API |
| `ragkart-db` | PostgreSQL primary store with `pgvector` extension | TCP/Postgres |
| `ragkart-queue` | Redis queue broker for asynchronous jobs | TCP/Redis |
| `ragkart-object` (optional in v1) | Artifact storage for exported reports | S3-compatible API |

## Logical Components
| Component | Owned Concerns | Inputs | Outputs |
| --- | --- | --- | --- |
| Strategy Registry | Parse/validate/version strategy specs | YAML strategy documents | Canonical strategy versions |
| Dataset Registry | Dataset metadata, split manifests, track definitions | Dataset files and annotations | Query sets for races |
| Race Orchestrator | Create race plans, schedule jobs, enforce determinism settings | Race request | Job graph and run records |
| Retrieval Pipeline | Chunking, retrieval, reranking, rewriting, abstention | Query + strategy version | Ranked contexts and answer package |
| Metrics Engine | Compute per-query and aggregate metrics | Query traces + gold labels | Metric records and penalty flags |
| League Engine | Cup scoring, handicaps, tie-breakers | Aggregated metrics | Leaderboard snapshots |
| Replay Builder | Construct query-level replay payloads | Persisted traces | UI-friendly replay model |
| Report Generator | Paper-ready tables and plots metadata | Race and league outputs | Export artifacts |

## Control Plane vs Execution Plane
### Control Plane (Synchronous)
- Strategy registration/validation.
- Dataset registration and split declaration.
- Race creation and status queries.
- Leaderboard and replay retrieval.

### Execution Plane (Asynchronous)
- Per-strategy, per-query race execution tasks.
- Metric computation tasks.
- Aggregation and cup scoring tasks.
- Export generation tasks.

## Primary Data Flows
1. User submits race request through CLI or API.
2. Orchestrator snapshots strategy versions and dataset split manifest.
3. Worker executes query pipeline for each strategy with deterministic settings.
4. Trace and metrics persist after each query execution.
5. League engine computes cup results when race reaches terminal state.
6. UI and CLI read leaderboard and replay projections.

## Boundary Contracts
| Boundary | Contract Requirements |
| --- | --- |
| CLI/UI to API | Stable versioned API endpoints; idempotent reads; asynchronous job handles for long operations |
| API to Worker | Queue message schema with deterministic execution context and immutable strategy snapshot |
| Worker to Storage | Transaction-safe writes for query trace, metric records, and status transitions |
| Metrics to League | Metric aggregates with cup eligibility flags and penalty annotations |

## Concurrency Model
- Race-level parallelism: strategies can run in parallel.
- Strategy-level parallelism: query batches can be executed concurrently with bounded worker pools.
- Ordering guarantee: aggregation waits for all required query-level metrics or declared terminal failure.

## Determinism Controls
- Seed propagated from race request into all stochastic pipeline steps.
- Dataset split and query ordering frozen by split manifest hash.
- Strategy definitions resolved to immutable version IDs before execution.
- Provider call parameters stored in trace to support rerun audits.

## Failure Domains and Isolation
| Failure Domain | Isolation Mechanism |
| --- | --- |
| External provider timeouts | Per-stage timeout and retry policy; mark query as stage-failed with reason |
| Worker crash | Queue retry with idempotent task keys and transaction checkpoints |
| Metric computation errors | Query-level quarantine; race can continue with flagged incomplete metrics |
| Storage availability issues | API returns degraded mode and blocks new races if consistency cannot be guaranteed |

## Scalability Path
- Vertical scale first: increase worker concurrency and database tuning.
- Horizontal path: split worker by task type (execution vs metrics vs reporting).
- Future extraction candidates: retrieval service, metrics service, reporting service.

## Quality Attribute Mapping
| Quality Attribute | Architectural Choice |
| --- | --- |
| Reproducibility | Immutable inputs, seed propagation, deterministic split manifests |
| Observability | Run IDs and stage traces across API, worker, and metrics pipeline |
| Extensibility | Plugin-like interfaces for retrievers, rerankers, and metric calculators |
| Cost Awareness | Cost estimator integrated at query and race aggregate levels |
| Debuggability | Replay projection built from persisted raw stage outputs |

