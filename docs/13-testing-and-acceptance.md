# Testing Strategy and Acceptance Criteria

## Purpose
Define the verification framework for correctness, reproducibility, and readiness at each milestone.

## Test Strategy Matrix
| Layer | Objective | Representative Tests |
| --- | --- | --- |
| Contract validation | Ensure schema and API contracts are enforced | Strategy DSL validation, dataset contract checks, API request/response contract tests |
| Pipeline behavior | Validate execution flow correctness | Stage transition tests, retry/timeout handling, partial-run semantics |
| Metrics correctness | Ensure metric formulas and aggregations are accurate | Unit tests for each metric, aggregation denominator checks, penalty application tests |
| Cup scoring | Validate ranking and eligibility logic | Disqualification rules, tie-break order, handicap guardrail tests |
| Persistence integrity | Ensure data consistency and idempotency | Unique constraint checks, transactional writes, replay materialization consistency |
| UI workflows | Validate critical user journeys | Race list/filtering, leaderboard cup switching, replay inspection flow |
| Performance and reliability | Validate operational envelope | Load tests for race execution and leaderboard reads, chaos/fault injections |

## Core Test Scenarios
1. Deterministic rerun equivalence with fixed seed and immutable inputs.
2. Cross-strategy fairness on identical query assignments.
3. Correct abstention behavior for answerable and unanswerable queries.
4. Faithfulness coverage on exact, partial, and missing citation overlaps.
5. Hallucination and uncited claim penalty enforcement.
6. Budget Cup disqualification on strict cap breaches.
7. Speed Cup disqualification on strict latency cap breaches.
8. Replay completeness for completed and failed query runs.
9. API pagination/filtering stability under large result sets.
10. Worker recovery from transient provider failures and retries.
11. Partial race semantics and caveat labeling.
12. Report generation completeness and metadata consistency.

## Determinism Test Requirements
- Baseline dataset and strategy fixture set.
- Fixed seed and fixed split configuration.
- Repeated race executions produce identical split manifest hash and materially identical metric outputs within tolerance.
- Any drift beyond tolerance is a release blocker.

## Fault Injection Requirements
| Fault Type | Expected System Behavior |
| --- | --- |
| Provider timeout | Retry policy applies; unresolved query marked timeout/stage-failed |
| Queue interruption | Tasks retried without duplicate terminal records |
| Database transient error | Retries where safe; race status remains consistent |
| Partial dependency outage | New race starts may be blocked; existing race errors are explicit |

## Non-Functional Validation
1. Leaderboard read latency within target at expected dataset sizes.
2. Race completion rate and queue stability under configured worker concurrency.
3. Logging and tracing coverage for race and query-level events.
4. Security checks for auth/authz, secret handling, and restricted replay access.

## Milestone Acceptance Criteria
### M0 Acceptance
- Strategy DSL schema and validation implemented.
- Deterministic split generation and race skeleton operational.
- Basic race status tracking with immutable strategy references.

### M1 Acceptance
- Core metrics implemented and persisted at query and aggregate scopes.
- Baseline strategy set can run end-to-end.
- Replay raw trace completeness for completed queries.

### M2 Acceptance
- Leaderboard API and UI operational for Accuracy Cup.
- Query replay UI supports retrieval/rerank/answer/citation diagnostics.
- Exported report includes mandatory summary tables.

### M3 Acceptance
- Budget and Speed cups implemented with strict and soft policy modes.
- Robustness track execution and scoring available.
- Handicap normalization applied with transparent breakdown.

### M4 Acceptance
- UX polish and reliability hardening completed.
- Public demo dataset packaged with governance controls.
- Operational runbooks and SLO alerting validated.

## Release Gates
1. All critical and high-severity defects resolved.
2. Determinism test suite passes for reference race set.
3. Contract tests pass for CLI and API surfaces.
4. Security baseline checks pass.
5. Acceptance criteria for target milestone met and signed off.

## Residual Risk Tracking
- Known limitations must be documented by milestone.
- Any deferred tests must have owner and due milestone.
- Risk log updated with likelihood, impact, and mitigation status.

