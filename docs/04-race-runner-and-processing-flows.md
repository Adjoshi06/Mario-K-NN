# Race Runner and Processing Flows

## Purpose
Specify race orchestration behavior and stage-by-stage processing flows required for deterministic, auditable, and recoverable strategy evaluation.

## Preconditions
1. Dataset version is registered and passes integrity checks.
2. Strategy versions are validated and immutable.
3. Split manifest exists or can be generated deterministically.
4. Runtime provider adapters are healthy.

## Race Lifecycle Overview
1. Request intake and validation.
2. Race plan creation.
3. Query execution across strategies.
4. Metric computation and aggregation.
5. Cup scoring and leaderboard materialization.
6. Report artifact generation.
7. Terminal status and audit finalization.

## Flow A: Strategy Ingestion
1. Load strategy YAML payload.
2. Validate against DSL schema.
3. Resolve defaults and normalize key ordering.
4. Compute configuration hash.
5. Persist `StrategyVersion` snapshot.
6. Return canonical `strategy_version_id`.

### Failure Branches
- Invalid schema: reject with `SchemaValidationError`.
- Semantic conflict: reject with `SemanticValidationError`.
- Duplicate version conflict: reject or require explicit override policy.

## Flow B: Deterministic Split Generation
1. Load query IDs from selected dataset version.
2. Sort query IDs lexicographically before randomization.
3. Apply seeded shuffling using race seed.
4. Assign queries to split buckets by configured ratios.
5. Persist split manifest containing ordered query IDs per split.
6. Compute and store split manifest hash.

### Determinism Guarantees
- Same dataset content hash + same seed + same split config => identical manifest hash.
- Split manifests are immutable once referenced by a race.

## Flow C: Race Execution Orchestration
1. Create race record in `pending`.
2. Create one `RaceStrategyEntry` per strategy version.
3. Queue execution tasks by strategy and query batch.
4. Transition race to `running` when first task starts.
5. Track progress counters for completed, failed, timed out query runs.
6. Mark each strategy entry terminal when all assigned queries are terminal.
7. Mark race terminal when all entries are terminal or unrecoverable error occurs.

## Flow D: Per-Query Execution Pipeline
1. Load query example and strategy config snapshot.
2. Optional query rewrite stage based on policy.
3. Retrieve candidates using configured retriever(s).
4. Optional reranking of candidates.
5. Construct generation context from selected candidates.
6. Produce answer candidate and citation map.
7. Apply abstention policy decision.
8. Persist raw stage trace and resource usage.
9. Trigger metric computation for this query run.

### Stage Trace Requirements
Each query trace must capture:
- input query and rewritten variants;
- retrieval candidates with scores and ranks;
- reranker scores and threshold decisions;
- final context used for generation;
- answer payload, citations, and abstention output;
- latency and token/cost usage per stage.

## Flow E: Metric Computation
1. Load `QueryRun` trace and gold labels.
2. Compute retrieval diagnostics (`hit_rate_at_k`, `mrr`).
3. Compute answer quality and citation faithfulness.
4. Compute abstention correctness.
5. Persist query-level metric records.
6. Update aggregate metrics for track and strategy scopes.

## Flow F: Cup Scoring
1. Wait for race to reach terminal state or configured minimum completeness threshold.
2. Build cup-eligible strategy set for each cup.
3. Apply penalties and handicap normalization.
4. Compute final cup score and ranking order.
5. Persist `CupResult` snapshot with rule version.

## Flow G: Replay Construction
1. Fetch query trace by `query_run_id`.
2. Transform raw trace into stable replay projection schema.
3. Attach metric outcomes and failure labels.
4. Serve replay payload to UI/CLI.

## Timeout, Retry, and Recovery
| Stage | Timeout Default | Retry Policy | Terminal Behavior |
| --- | --- | --- | --- |
| Query rewrite | 5 seconds | 1 retry on transient provider errors | Continue without rewrite if policy allows fallback |
| Retrieval | 3 seconds per retriever | 2 retries on transient index errors | Mark query stage failed if unresolved |
| Rerank | 5 seconds | 1 retry | Continue with pre-rerank order if fallback enabled |
| Generation | 15 seconds | 1 retry | Mark timeout if unresolved |
| Metric compute | 10 seconds | 2 retries | Quarantine query metrics if unresolved |

## Partial Run Handling
- A race can end as `partial` if configured completeness threshold is met and unresolved failures remain.
- Cup scoring on partial races must include caveat flags and exclude ineligible entries.
- Replay remains available for completed and failed query runs.

## Idempotency Rules
1. Query execution task key: `(race_id, race_strategy_entry_id, query_id, attempt_index)`.
2. Aggregate computations use upsert semantics keyed by `(race_id, scope_type, scope_id, metric_name)`.
3. Replayed task reprocessing must not duplicate metric records for same query attempt.

## Throughput and Resource Controls
- Configurable worker concurrency by stage type.
- Back-pressure thresholds on queue depth.
- Provider request rate limits enforced per adapter and model.
- Batch size tuning for query assignment to avoid long-tail stragglers.

