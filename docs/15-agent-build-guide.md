# Agent Build Guide

## Purpose
Provide an implementation sequence that allows a coding agent to build the full platform with no unresolved design decisions.

## Build Principles
1. Implement contracts first, then behavior, then product surfaces.
2. Keep every milestone runnable and testable.
3. Preserve deterministic and auditability constraints from day one.

## Required Inputs Before Implementation
1. PRD (`PRD.md`).
2. Technical docs `00` through `14`.
3. Target environment defaults:
  - Python + FastAPI
  - PostgreSQL + `pgvector`
  - Redis queue
  - Docker single-host topology

## Implementation Sequence
### Phase 1: Foundation Contracts
1. Materialize domain models from `02-domain-model-and-data-contracts.md`.
2. Implement strategy DSL validation and normalization from `03-strategy-dsl-spec.md`.
3. Implement dataset and split manifest registration with deterministic hashing.
4. Implement registry APIs and CLI stubs for strategy and dataset management.

Checkpoint:
- Strategy and dataset contracts validate end-to-end.
- Split manifest determinism test passes.

### Phase 2: Race Orchestration Core
1. Implement race creation, status model, and orchestration records.
2. Implement queue-backed worker execution skeleton.
3. Implement query pipeline stage interfaces (rewrite, retrieval, rerank, generation, abstention).
4. Persist stage traces for replay reconstruction.

Checkpoint:
- Race status transitions follow defined state model.
- Query runs produce complete trace envelopes.

### Phase 3: Metrics and League Engine
1. Implement metric registry and query-level computations from `05-evaluation-methodology.md`.
2. Implement aggregate metric computation and persistence.
3. Implement cup scoring and rule versioning from `06-league-rules-and-cups.md`.
4. Implement leaderboard read models and endpoints.

Checkpoint:
- Accuracy cup results available for completed race.
- Penalty and tie-break logic validated with tests.

### Phase 4: Interface Surfaces
1. Implement CLI commands from `07-cli-spec.md`.
2. Implement API endpoints from `08-api-spec.md`.
3. Implement dashboard views from `09-ui-functional-spec.md`.
4. Implement replay explorer and report artifact flows.

Checkpoint:
- End user can start race, view standings, inspect replay, generate report.

### Phase 5: Constraints and Robustness
1. Implement Budget and Speed cup policies (strict and soft).
2. Implement robustness track generation and scoring.
3. Implement handicap normalization and leaderboard breakdown fields.

Checkpoint:
- M3 acceptance scenarios pass for constrained and adversarial evaluations.

### Phase 6: Hardening and Release
1. Implement observability requirements from `11-observability-and-operations.md`.
2. Implement security and governance controls from `12-security-and-governance.md`.
3. Validate acceptance matrix in `13-testing-and-acceptance.md`.
4. Complete operational runbooks and rollout readiness from `14-implementation-roadmap.md`.

Checkpoint:
- M4 release gates satisfied.

## Interface-First Build Order
1. Domain contracts and schema.
2. Strategy and dataset ingestion interfaces.
3. Race orchestration interfaces.
4. Metric and cup interfaces.
5. Replay and reporting interfaces.
6. UI consumption interfaces.

## Decision Locks (Do Not Reopen During Build)
1. Deterministic split and seed propagation are mandatory.
2. Strategy and dataset versions are immutable snapshots.
3. Cup scoring always references explicit rule version.
4. Replay is constructed from persisted trace data, not reconstructed from logs.
5. Cost and latency caps are enforceable at cup-scoring level with strict and soft policies.

## Validation Checklist by Capability
| Capability | Required Validation |
| --- | --- |
| Strategy registration | Schema + semantic validation with deterministic normalization |
| Race execution | State transitions, retries/timeouts, trace persistence |
| Metrics | Formula correctness, aggregation consistency, missing-data handling |
| Leaderboard | Eligibility, penalties, handicap, tie-break determinism |
| Replay | Completeness of retrieval/rerank/answer/citation stages |
| Report export | Artifact generation and metadata integrity |

## Agent Execution Rules
1. Never bypass contract validation for convenience.
2. Never mutate completed race inputs (strategy version, dataset version, split manifest).
3. Always emit correlation IDs through API, worker, and replay records.
4. Treat partial race semantics as first-class output, not silent failure.

## Handoff Artifacts for Completion
1. Passing test evidence mapped to `13-testing-and-acceptance.md`.
2. API and CLI compatibility report against `07` and `08`.
3. Operational readiness checklist completion from `11` and `12`.
4. Milestone completion report mapped to `14-implementation-roadmap.md`.

