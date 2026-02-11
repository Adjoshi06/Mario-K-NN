# RAG Kart Technical Documentation Index

## Purpose
This folder contains the decision-complete technical blueprint for implementing RAG Kart from M0 through M4 without additional architecture decisions.

## Reading Order
1. `00-product-context.md`
2. `01-system-architecture.md`
3. `02-domain-model-and-data-contracts.md`
4. `03-strategy-dsl-spec.md`
5. `04-race-runner-and-processing-flows.md`
6. `05-evaluation-methodology.md`
7. `06-league-rules-and-cups.md`
8. `07-cli-spec.md`
9. `08-api-spec.md`
10. `09-ui-functional-spec.md`
11. `10-storage-and-infra-spec.md`
12. `11-observability-and-operations.md`
13. `12-security-and-governance.md`
14. `13-testing-and-acceptance.md`
15. `14-implementation-roadmap.md`
16. `15-agent-build-guide.md`

## PRD Requirement Coverage
| PRD Area | Primary Docs |
| --- | --- |
| Strategy definition and versioning | `02`, `03` |
| Race runner and deterministic execution | `01`, `04` |
| Metrics and diagnostics | `05` |
| Cups, penalties, handicaps | `06` |
| CLI and web UX surfaces | `07`, `08`, `09` |
| Export/reporting | `08`, `09`, `13` |
| Reproducibility and extensibility | `01`, `04`, `05`, `12` |
| Ops/security/governance | `10`, `11`, `12` |
| Milestones and implementation sequence | `14`, `15` |

## Implementation Guidance
- Use `15-agent-build-guide.md` as the execution plan.
- Treat all contracts and rule versions as immutable once races are executed.
- Validate each milestone against `13-testing-and-acceptance.md` before advancing.

