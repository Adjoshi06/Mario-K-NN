# Implementation Roadmap

## Purpose
Provide a decision-complete delivery plan from M0 to M4 with dependencies, risks, and completion criteria.

## Roadmap Overview
| Milestone | Theme | Primary Deliverables |
| --- | --- | --- |
| M0 | Foundation | Strategy DSL, dataset registry basics, deterministic race scaffold |
| M1 | Evaluation Core | Query execution pipeline, core metrics, baseline strategies |
| M2 | Product Surface | Leaderboard API/UI, replay diagnostics, report generation |
| M3 | Constraint and Robustness | Budget/Speed cups, handicap, adversarial track |
| M4 | Hardening and Demo | UX refinement, operational polish, demo dataset release |

## Workstream Breakdown
1. Platform Core (registry, orchestration, storage).
2. Retrieval and Evaluation (pipeline stages and metrics).
3. Product Interfaces (CLI, API, UI).
4. Operations and Governance (observability, security, policies).

## Milestone Detail
### M0 Detailed Scope
- Implement strategy DSL parser, validator, and version registry.
- Implement dataset version registration metadata and split manifest generation.
- Implement race creation and deterministic execution context persistence.

Dependencies:
- Finalized contracts in `02` and `03`.
- Storage schema base tables.

Exit Criteria:
- Race can be created with immutable strategy and split references.
- Determinism controls are persisted and visible via API/CLI.

### M1 Detailed Scope
- Implement query-level execution pipeline stages.
- Integrate retriever/reranker/generation adapter interfaces.
- Implement metric engine for core metrics and persistence.
- Add baseline strategy configurations and benchmark race fixture.

Dependencies:
- Worker queue and retry semantics.
- Provider adapters with usage telemetry.

Exit Criteria:
- End-to-end race completes on reference dataset.
- Query-level replay data is complete and inspectable.

### M2 Detailed Scope
- Implement leaderboard computation API and read models.
- Build dashboard pages for race list/detail, leaderboard, replay explorer.
- Implement report artifact generation pipeline and listing endpoints.

Dependencies:
- Cup scoring (at least Accuracy Cup).
- Replay projection read model.

Exit Criteria:
- User can select race, inspect leaderboard, drill into query replay, generate report.

### M3 Detailed Scope
- Implement Budget and Speed cup policies with strict/soft modes.
- Add robustness track generation and scoring.
- Add handicap normalization and transparent score breakdown fields.

Dependencies:
- M1 metric completeness and M2 UI/API surfacing.

Exit Criteria:
- Constraint-aware ranking operational and validated with acceptance tests.

### M4 Detailed Scope
- Improve UI clarity and responsiveness for demo quality.
- Harden operations (canary race, alert tuning, runbook validation).
- Package public demo dataset and governance metadata.

Dependencies:
- Stable M3 system behavior and observability maturity.

Exit Criteria:
- Demo-ready reliability and documented operational procedures.

## Dependency Graph (High Level)
1. Contracts and schema definitions -> storage and API skeleton.
2. API skeleton + worker runtime -> execution pipeline.
3. Execution pipeline -> metrics and cup scoring.
4. Metrics and cup scoring -> leaderboard and replay UX.
5. Full product surface -> hardening and demo packaging.

## Resource and Ownership Model
| Workstream | Primary Owner Role | Supporting Role |
| --- | --- | --- |
| Core platform | Backend engineer | Data engineer |
| Retrieval and metrics | ML/retrieval engineer | Backend engineer |
| API and CLI | Backend engineer | QA engineer |
| UI dashboard | Frontend engineer | Product designer |
| Operations/security | Platform engineer | Security reviewer |

## Risk Register
| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Metric ambiguity causes ranking disputes | Medium | High | Metric registry, explicit formulas, rule versioning |
| Provider latency/cost volatility | High | Medium | Pricing snapshots, retries/timeouts, budget policies |
| Replay payload size growth | Medium | Medium | Trace verbosity controls and projection optimization |
| Dataset quality gaps | Medium | High | Curated baseline set and iterative labeling plan |

## Readiness Gates by Milestone
1. Contract gate: interfaces are stable and documented.
2. Quality gate: milestone acceptance tests pass.
3. Operational gate: required observability and runbooks exist.
4. Governance gate: auditability and versioning controls are active.

## Rollout Approach
- Internal alpha at M2 with curated datasets.
- Constraint-aware beta at M3 for strategy selection workflows.
- Public demo launch target at M4 with hardened defaults.

## Post-M4 Backlog Candidates
1. Multi-tenant identity and workspace isolation.
2. Advanced statistical significance suite.
3. External integrations for experiment tracking platforms.
4. Extended visualization themes and richer replay comparison tools.

