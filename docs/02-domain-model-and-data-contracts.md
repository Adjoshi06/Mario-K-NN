# Domain Model and Data Contracts

## Purpose
Define canonical entities, identifiers, lifecycle states, and validation requirements so implementation can create consistent storage and API contracts.

## Identifier and Timestamp Standards
- Identifier format: ULID string for all top-level entities.
- Timestamps: UTC ISO 8601 with millisecond precision.
- Monetary values: decimal with currency code (`USD` for v1).
- Durations: integer milliseconds.

## Core Entities
| Entity | Description | Key Relationships |
| --- | --- | --- |
| Dataset | Registered QA corpus with gold answers and citation spans | Has many `DatasetVersion`, `Track`, `QueryExample` |
| DatasetVersion | Immutable snapshot of dataset content | Belongs to `Dataset`; used by `Race` |
| Track | Named subset/category of queries | Belongs to `DatasetVersion`; has many `QueryExample` |
| QueryExample | Single QA record with gold references | Belongs to `Track` |
| Strategy | Logical strategy family | Has many `StrategyVersion` |
| StrategyVersion | Immutable parsed DSL snapshot with resolved defaults | Used by `RaceStrategyEntry` |
| Race | Multi-strategy execution against one dataset split | Has many `RaceStrategyEntry`, `QueryRun` |
| RaceStrategyEntry | Binding of one strategy version to a race | Belongs to `Race` and `StrategyVersion` |
| QueryRun | Execution result for one query and one strategy entry | Has many retrieval/rerank/claim records |
| MetricRecord | Atomic metric value at defined scope | Belongs to `QueryRun` or aggregate scope |
| CupResult | Ranking output for a cup | Belongs to `Race` |
| ReplayView | Materialized diagnostic projection for UI | Derived from `QueryRun` and associated records |
| ReportArtifact | Export metadata for generated reports | Belongs to `Race` |

## Dataset Contract
### Dataset
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `dataset_id` | ULID | Yes | Stable identity for logical dataset |
| `name` | String | Yes | Human readable |
| `description` | String | No | Free text |
| `owner` | String | Yes | Internal team identifier |
| `created_at` | Timestamp | Yes | Audit field |

### DatasetVersion
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `dataset_version_id` | ULID | Yes | Immutable snapshot ID |
| `dataset_id` | ULID | Yes | Parent dataset |
| `version_label` | String | Yes | Semantic version or date tag |
| `content_hash` | String | Yes | Hash of normalized dataset payload |
| `query_count` | Integer | Yes | Total records |
| `created_at` | Timestamp | Yes | Audit field |

### QueryExample
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `query_id` | ULID | Yes | Unique per dataset version |
| `question_text` | String | Yes | Prompt shown to strategy |
| `gold_answer` | String | Yes | Reference answer |
| `gold_citations` | Array of CitationSpan | Yes | At least one for answerable queries |
| `is_answerable` | Boolean | Yes | Required for abstention metrics |
| `track_name` | String | Yes | Slice assignment |
| `metadata` | JSON object | No | Tags such as domain, difficulty |

### CitationSpan
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `source_doc_id` | String | Yes | Document identifier |
| `start_char` | Integer | Yes | Inclusive start offset |
| `end_char` | Integer | Yes | Exclusive end offset |
| `span_text_hash` | String | Yes | Hash for integrity checks |

## Strategy Contract
### Strategy
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `strategy_id` | String | Yes | Logical strategy slug |
| `name` | String | Yes | Display name |
| `owner` | String | Yes | Maintainer |
| `created_at` | Timestamp | Yes | Audit field |

### StrategyVersion
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `strategy_version_id` | String | Yes | Canonical format: `<strategy_id>:<semver>` |
| `strategy_id` | String | Yes | Parent strategy |
| `dsl_version` | String | Yes | Supported DSL schema version |
| `normalized_config` | JSON object | Yes | Defaults resolved and validated |
| `config_hash` | String | Yes | Immutable identity hash |
| `created_at` | Timestamp | Yes | Audit field |

## Race and Execution Contracts
### Race
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `race_id` | ULID | Yes | Primary execution unit |
| `dataset_version_id` | ULID | Yes | Immutable dataset snapshot |
| `split_manifest_id` | ULID | Yes | Frozen split and order |
| `seed` | Integer | Yes | Determinism source |
| `requested_by` | String | Yes | Actor identity |
| `status` | Enum | Yes | `pending`, `running`, `completed`, `failed`, `cancelled`, `partial` |
| `started_at` | Timestamp | No | Set on first task start |
| `ended_at` | Timestamp | No | Set on terminal status |

### RaceStrategyEntry
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `race_strategy_entry_id` | ULID | Yes | Unique link record |
| `race_id` | ULID | Yes | Parent race |
| `strategy_version_id` | String | Yes | Immutable strategy |
| `status` | Enum | Yes | `pending`, `running`, `completed`, `failed`, `partial` |
| `error_summary` | String | No | Present on failures |

### QueryRun
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `query_run_id` | ULID | Yes | Query-level trace record |
| `race_strategy_entry_id` | ULID | Yes | Parent binding |
| `query_id` | ULID | Yes | Dataset query |
| `status` | Enum | Yes | `completed`, `stage_failed`, `timeout`, `abstained` |
| `latency_ms` | Integer | Yes | End-to-end query latency |
| `token_input` | Integer | No | Provider usage |
| `token_output` | Integer | No | Provider usage |
| `cost_estimate_usd` | Decimal | Yes | Computed estimate |
| `raw_trace` | JSON object | Yes | Stage-by-stage diagnostic payload |
| `created_at` | Timestamp | Yes | Audit field |

## Metrics Contract
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `metric_record_id` | ULID | Yes | Unique metric record |
| `race_id` | ULID | Yes | Parent race |
| `scope_type` | Enum | Yes | `query`, `track`, `strategy`, `race` |
| `scope_id` | String | Yes | Entity identifier for scope |
| `metric_name` | String | Yes | Canonical metric key |
| `metric_value` | Decimal | Yes | Numeric value |
| `unit` | String | Yes | `ratio`, `ms`, `usd`, `count` |
| `cup_context` | String | No | Cup-specific derivation context |
| `computed_at` | Timestamp | Yes | Audit field |

## CupResult Contract
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `cup_result_id` | ULID | Yes | Unique result artifact |
| `race_id` | ULID | Yes | Parent race |
| `cup_name` | Enum | Yes | `accuracy`, `budget`, `speed`, `robustness` |
| `ranked_entries` | JSON array | Yes | Ordered standings with score details |
| `rule_version` | String | Yes | Cup rules snapshot version |
| `created_at` | Timestamp | Yes | Audit field |

## Lifecycle State Models
### Race State Transitions
1. `pending` -> `running` when first execution task starts.
2. `running` -> `completed` when all strategy entries are terminal with no fatal race-level errors.
3. `running` -> `partial` when one or more entries are partial but race can still score with declared caveats.
4. `running` -> `failed` on unrecoverable orchestration or data integrity failure.
5. Any non-terminal -> `cancelled` by explicit user cancellation.

### QueryRun Terminal Semantics
- `completed`: answer path executed successfully (including abstain decision).
- `abstained`: explicit abstention output from policy with successful processing.
- `stage_failed`: one stage failed and no retry recovered.
- `timeout`: execution exceeded configured deadline.

## Validation Rules
1. `gold_citations` must be non-empty when `is_answerable` is true.
2. `end_char` must be greater than `start_char` for all spans.
3. `strategy_version_id` immutable after race starts.
4. Metric keys must come from controlled registry.
5. `split_manifest_id` must reference deterministic query order.

## Versioning and Compatibility
- Dataset and strategy versions are immutable snapshots.
- API exposes both current and explicit version selection.
- New fields may be added as backward-compatible optional fields.
- Field deletions or semantic changes require major version bump of affected contract.

