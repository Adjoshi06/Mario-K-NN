# RAG Kart Technical Context

## Document Purpose
This document translates the PRD into an engineering baseline for implementation. It defines scope, success criteria, and operating constraints that all technical specifications in `docs/` must satisfy.

## Product Definition
RAG Kart is a retrieval strategy evaluation platform where each strategy is a "kart" and each dataset slice is a "track." The platform runs head-to-head strategy races on identical inputs, scores performance across quality, latency, and cost dimensions, and exposes diagnostics that explain why one strategy beats another.

## Problem Statement
RAG systems are tuned through many interacting choices (chunking, retrieval, reranking, query rewriting, abstention) and those choices are hard to compare causally. Existing evaluations often fail to:
- normalize strategy comparisons on identical data;
- connect aggregate metrics to per-query failure reasons;
- support budget and latency constrained decision-making.

## Goals and Engineering Translation
| Product Goal | Engineering Outcome |
| --- | --- |
| Standardized strategy comparison | Versioned DSL, deterministic runner, canonical metric pipeline |
| Systematic experimentation and ablations | Explicit strategy composition, reusable datasets/splits, run metadata |
| Fun but rigorous results exploration | Leaderboard and replay UX backed by auditable traces |
| Constraint-aware strategy selection | Cup rules for budget and latency with transparent penalties/handicaps |

## Non-Goals
- Generic MLOps orchestration platform.
- Agent framework for arbitrary tool use.
- Full multi-tenant SaaS for external customers in v1.

## Target Users
| Persona | Primary Need | Key Action in System |
| --- | --- | --- |
| RAG Engineer | Improve answer quality with evidence | Run races and inspect query-level failures |
| PM/Tech Lead | Choose strategy under constraints | Use Budget/Speed cups and shortlist top candidates |
| Research-Oriented Builder | Compare variants scientifically | Run ablations, export reports, validate stability |

## Core User Journeys
1. Define or update one or more strategy specifications.
2. Select dataset and deterministic split configuration.
3. Execute race across all selected strategies.
4. Review leaderboard by selected cup and constraints.
5. Replay specific failed queries to inspect retrieval and citation behavior.
6. Export report artifacts for decision records.

## Scope by Milestone
| Milestone | In Scope |
| --- | --- |
| M0 | Strategy DSL, validation, race runner skeleton, deterministic execution controls |
| M1 | Core metrics, baseline strategies, trace persistence |
| M2 | Leaderboard and query replay interfaces and UI |
| M3 | Budget/Speed cups, robustness track, handicap rules |
| M4 | Polished UX, public demo dataset packaging, operational hardening |

## Success Criteria
1. Stable strategy ordering across reruns on same dataset and seed.
2. Top three strategies under cost caps identified with traceable rationale.
3. Failures attributable to specific pipeline stages (retrieval, rerank, generation, citation).

## Measurable KPIs
| KPI | Definition | Target for Initial Release |
| --- | --- | --- |
| Ranking Stability | Pairwise agreement of strategy ordering across reruns | >= 0.9 Kendall-style rank correlation on repeated runs |
| Replay Explainability | Fraction of failing queries with complete stage traces | 100% |
| Determinism | Rerun variance under fixed seed and unchanged inputs | Near-zero metric drift within tolerated numeric epsilon |
| Report Completeness | Required tables/plots present in export bundle | 100% required sections generated |

## Constraints and Defaults
- Stack default: Python services with FastAPI interfaces.
- Deployment default: single-host Docker composition.
- Storage default: PostgreSQL with `pgvector`.
- Model integrations: provider-agnostic adapters, OpenAI as reference default.
- UI scope: functional dashboard MVP with leaderboard and replay.
- Methodology: pragmatic and reproducible, not full academic statistical protocol.

## Canonical Terminology
| Term | Definition |
| --- | --- |
| Strategy | Versioned pipeline configuration combining chunking, retrieval, rerank, rewrite, abstention policies |
| Kart | UI metaphor for a strategy instance in competition |
| Track | Dataset slice/category evaluated independently |
| Race | Execution run where multiple strategies are evaluated on identical query sets |
| Cup | Ranking mode with rule set and constraints (Accuracy, Budget, Speed, Robustness) |
| Replay | Query-level diagnostic view of full execution trace |
| Handicap | Normalization mechanism adjusting score under budget/latency constraints |

