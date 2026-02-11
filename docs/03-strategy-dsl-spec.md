# Strategy DSL Specification

## Purpose
Define the canonical, versioned YAML strategy format used to configure RAG pipeline behavior for races.

## DSL Design Principles
1. Explicit over implicit: all impactful behavior fields are represented.
2. Composable stages: chunking, retrieval, rerank, rewrite, generation, abstention defined independently.
3. Safe defaults: unspecified optional values resolve to deterministic defaults.
4. Immutable versions: normalized strategy payload produces stable version identity.

## Top-Level Schema
| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `apiVersion` | String | Yes | DSL schema version, for example `ragkart/v1` |
| `kind` | String | Yes | Must be `Strategy` |
| `metadata` | Object | Yes | Strategy identity and descriptive metadata |
| `spec` | Object | Yes | Stage configurations and policy controls |

## Metadata Contract
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `metadata.name` | String | Yes | Human readable name |
| `metadata.strategy_id` | String | Yes | Stable slug, lowercase and dash-separated |
| `metadata.version` | String | Yes | Semantic version |
| `metadata.description` | String | No | Free text |
| `metadata.tags` | Array[String] | No | Taxonomy tags for filtering |
| `metadata.owner` | String | Yes | Team or individual owner |

## Stage Configuration Contract (`spec`)
| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `chunking` | Object | Yes | Document chunking method and parameters |
| `retrieval` | Object | Yes | Retriever modes and fusion behavior |
| `reranker` | Object | No | Optional reranker behavior |
| `query_rewrite` | Object | No | Query rewriting policy |
| `generation` | Object | Yes | Answer generation settings |
| `abstention` | Object | Yes | Abstention decision policy |
| `budgets` | Object | No | Soft or hard limits on latency/cost/tokens |
| `diagnostics` | Object | No | Trace verbosity controls |

## Chunking Spec
| Field | Type | Required | Allowed Values / Rules |
| --- | --- | --- | --- |
| `method` | String | Yes | `fixed_tokens`, `semantic`, `sentence_window` |
| `chunk_size` | Integer | Conditional | Required for `fixed_tokens` and `sentence_window` |
| `chunk_overlap` | Integer | No | Must be less than `chunk_size` |
| `separator_policy` | String | No | `none`, `sentence`, `paragraph` |
| `max_chunks_per_doc` | Integer | No | Positive integer |

## Retrieval Spec
| Field | Type | Required | Allowed Values / Rules |
| --- | --- | --- | --- |
| `mode` | String | Yes | `bm25`, `dense`, `hybrid` |
| `top_k` | Integer | Yes | Positive integer |
| `bm25_weight` | Decimal | Conditional | Required if mode is `hybrid` |
| `dense_weight` | Decimal | Conditional | Required if mode is `hybrid`; sum of weights must equal 1.0 |
| `dense_model` | String | Conditional | Required for `dense` and `hybrid` |
| `filters` | Object | No | Metadata constraints |
| `candidate_pool_k` | Integer | No | Must be >= `top_k` |

## Reranker Spec
| Field | Type | Required | Allowed Values / Rules |
| --- | --- | --- | --- |
| `enabled` | Boolean | Yes | Enables reranking stage |
| `provider` | String | Conditional | Required when enabled |
| `model` | String | Conditional | Required when enabled |
| `score_threshold` | Decimal | No | Range [0, 1] |
| `max_rerank_k` | Integer | No | Positive integer, defaults to retrieval `top_k` |

## Query Rewrite Spec
| Field | Type | Required | Allowed Values / Rules |
| --- | --- | --- | --- |
| `enabled` | Boolean | Yes | Enables rewrite stage |
| `policy` | String | Conditional | `none`, `single_pass`, `multi_query` |
| `max_rewrites` | Integer | No | Positive integer, only for `multi_query` |
| `preserve_entities` | Boolean | No | Defaults to true |

## Generation Spec
| Field | Type | Required | Allowed Values / Rules |
| --- | --- | --- | --- |
| `provider` | String | Yes | Adapter name, for example `openai` |
| `model` | String | Yes | Model identifier |
| `temperature` | Decimal | No | Range [0, 2], default 0 |
| `max_output_tokens` | Integer | Yes | Positive integer |
| `citation_mode` | String | Yes | `required`, `preferred`, `off` |

## Abstention Spec
| Field | Type | Required | Allowed Values / Rules |
| --- | --- | --- | --- |
| `policy` | String | Yes | `never`, `threshold`, `insufficient_evidence` |
| `confidence_threshold` | Decimal | Conditional | Required for threshold-based policies |
| `min_citations` | Integer | No | Minimum citation count for non-abstain answer |
| `response_template` | String | No | Structured abstain response type |

## Budget Spec
| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `max_latency_ms` | Integer | No | Hard cap per query |
| `max_cost_usd_per_query` | Decimal | No | Hard cap per query |
| `max_input_tokens` | Integer | No | Hard cap per query |
| `enforcement_mode` | String | No | `warn`, `strict` |

## Defaults Resolution
1. Missing optional stage blocks are materialized with deterministic defaults.
2. `reranker.enabled` default is false.
3. `query_rewrite.enabled` default is false.
4. `generation.temperature` default is 0.
5. `abstention.policy` default is `never` unless cup policy overrides.
6. `diagnostics.trace_level` default is `standard`.

## Validation Rules
1. Top-level `apiVersion` and `kind` must match supported constants.
2. `metadata.strategy_id` must be stable and unique within registry.
3. `metadata.version` must be semantic version and monotonic for same strategy ID.
4. If retrieval mode is `hybrid`, both weights are required and must sum to 1.0.
5. If budgets are strict, race runner must enforce hard failure/abstain behavior on limit breach.
6. `citation_mode=required` mandates answer outputs include citation mapping in trace.

## Canonical Strategy Version ID
- Version ID format: `<metadata.strategy_id>:<metadata.version>`.
- Config hash computed on normalized payload after defaults and key ordering normalization.
- Duplicate hash with different version label is rejected unless explicitly forced by admin policy.

## Compatibility Policy
- New optional fields: minor DSL version.
- New required fields or changed semantics: major DSL version.
- Runtime supports at least current and previous major DSL versions in v1.

## Error Model for Invalid Specs
| Error Class | Trigger | Required Error Payload |
| --- | --- | --- |
| `SchemaValidationError` | Missing or malformed required field | field path, expected type/rule, received value |
| `SemanticValidationError` | Contradictory or invalid combinations | field path, violated constraint, remediation hint |
| `VersionConflictError` | Duplicate version or non-monotonic version | strategy ID, conflicting version, existing hash |

