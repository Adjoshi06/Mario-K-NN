# Storage and Infrastructure Specification

## Purpose
Define persistence model, indexing, deployment topology, and operational infrastructure defaults for single-host Docker deployment.

## Storage Technology Choices
| Concern | Technology | Rationale |
| --- | --- | --- |
| Relational and analytical records | PostgreSQL | Strong transactional guarantees and SQL analytics |
| Vector retrieval support | `pgvector` extension | Unified storage and simplified operations |
| Job queue | Redis | Lightweight async task broker |
| Artifact storage | Local volume or S3-compatible object store | Flexible report export storage options |

## PostgreSQL Schema Domains
1. Registry domain: datasets, strategies, versions, split manifests.
2. Execution domain: races, strategy entries, query runs, stage traces.
3. Evaluation domain: metric records, cup results.
4. Reporting domain: artifacts and metadata.
5. Governance domain: audit events and rule/version snapshots.

## Required Tables (Conceptual)
| Table | Primary Key | Critical Indexes |
| --- | --- | --- |
| `datasets` | `dataset_id` | `name`, `created_at` |
| `dataset_versions` | `dataset_version_id` | `dataset_id`, `content_hash` unique |
| `tracks` | `track_id` | `dataset_version_id`, `track_name` |
| `queries` | `query_id` | `dataset_version_id`, `track_id` |
| `strategies` | `strategy_id` | `owner`, `name` |
| `strategy_versions` | `strategy_version_id` | `strategy_id`, `config_hash` unique |
| `split_manifests` | `split_manifest_id` | `dataset_version_id`, `seed`, `manifest_hash` |
| `races` | `race_id` | `dataset_version_id`, `status`, `created_at` |
| `race_strategy_entries` | `race_strategy_entry_id` | `race_id`, `strategy_version_id`, `status` |
| `query_runs` | `query_run_id` | `(race_strategy_entry_id, query_id)` unique, `status` |
| `retrieval_hits` | composite | `query_run_id`, `rank` |
| `rerank_results` | composite | `query_run_id`, `rank` |
| `metric_records` | `metric_record_id` | `(race_id, scope_type, scope_id, metric_name)` |
| `cup_results` | `cup_result_id` | `race_id`, `cup_name` |
| `report_artifacts` | `report_artifact_id` | `race_id`, `status`, `created_at` |
| `audit_events` | `audit_event_id` | `entity_type`, `entity_id`, `created_at` |

## Vector Indexing Strategy
- Embeddings stored in dedicated table linked to source chunks.
- `pgvector` index type selected per workload:
  - IVFFlat for larger corpora with approximate nearest-neighbor speedups.
  - HNSW where supported and justified by workload profile.
- Separate index namespaces per dataset version to avoid cross-version leakage.

## Partitioning and Retention
| Data Class | Retention Default | Partition Strategy |
| --- | --- | --- |
| Query traces | 180 days | Partition by race creation month |
| Metric records | 365 days | Partition by race creation month |
| Cup results | 365 days | No partition needed at low volume |
| Audit events | 365 days | Partition by creation month |
| Report artifacts | 180 days | External object storage lifecycle if enabled |

## Consistency and Transaction Rules
1. Race status transitions and strategy entry updates must be transactional.
2. Query trace and query-level metrics should commit atomically where feasible.
3. Aggregates can be eventually consistent but must include generation timestamp and source version metadata.

## Infrastructure Topology
### Core Services
1. API service container.
2. Worker service container.
3. UI service container.
4. PostgreSQL container.
5. Redis container.

### Network
- Internal Docker network for service-to-service traffic.
- API and UI exposed via host ports.
- Database and queue not directly exposed externally by default.

## Configuration Management
| Category | Mechanism |
| --- | --- |
| Service config | Environment variables |
| Secrets | Environment-injected secret manager or `.env` for local development |
| Rule versions | Persisted in database and loaded by API/worker |
| Provider pricing | Versioned pricing records at race start |

## Environment Variable Categories
1. Database connection and pool settings.
2. Queue broker settings.
3. Provider adapter credentials.
4. Runtime limits (timeouts, concurrency, retries).
5. Feature flags (robustness cup, report types, strict enforcement).

## Backups and Recovery
- Daily logical backup of PostgreSQL.
- Point-in-time recovery target optional for production-like environments.
- Report artifact backup policy aligned with storage backend lifecycle.
- Recovery runbook must include integrity checks for race and metric tables.

## Performance Targets (Initial)
| Target | Value |
| --- | --- |
| API p95 read latency | <= 300 ms for leaderboard and race status reads |
| Query-run write throughput | Sustained writes under configured worker concurrency without queue backlog growth |
| Race completion predictability | Completion time variance within defined operational envelope per dataset size tier |

## Capacity Planning Inputs
- Number of strategies per race.
- Queries per dataset split.
- Average retrieval candidate count.
- Provider response latency distribution.
- Trace verbosity level.

## Migration Policy
- Schema migrations must be additive when possible.
- Breaking schema changes require migration plan and compatibility window.
- All migrations must include rollback instructions and post-migration verification checks.

