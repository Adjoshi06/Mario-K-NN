# Evaluation Methodology

## Purpose
Define metric computation and aggregation rules that are reproducible, interpretable, and suitable for strategy ranking under constraints.

## Metric Categories
1. Answer quality metrics.
2. Citation and faithfulness metrics.
3. Abstention behavior metrics.
4. Retrieval diagnostics.
5. Efficiency metrics (latency, tokens, cost).
6. Rule-based penalties.

## Query-Level Metric Definitions
| Metric | Definition | Range |
| --- | --- | --- |
| Grounded Accuracy | Correctness of final answer against gold answer under evidence constraints | 0 to 1 |
| Faithfulness Coverage | Fraction of answer claims supported by cited gold spans | 0 to 1 |
| Abstention Correctness | 1 if abstain decision matches answerability label, else 0 | 0 or 1 |
| Hit Rate at K | 1 if at least one gold-supporting source is in top K retrieval results | 0 or 1 |
| MRR | Reciprocal rank of first gold-supporting retrieval result | 0 to 1 |
| Latency | End-to-end query runtime | milliseconds |
| Input Tokens | Provider-reported or estimated input tokens | count |
| Output Tokens | Provider-reported or estimated output tokens | count |
| Estimated Cost | Token-based cost estimate by model pricing table | USD |

## Grounded Accuracy Method
1. Parse final answer and normalize for evaluation.
2. Compare answer content to gold answer using rubric-based matcher.
3. Enforce grounding: answers that are otherwise correct but unsupported by retrieved evidence receive reduced score according to penalty policy.
4. Output scalar `grounded_accuracy` in [0,1].

## Faithfulness Coverage Method
1. Extract atomic claims from generated answer.
2. Map each claim to cited spans provided by strategy output.
3. Check overlap between cited spans and gold citation spans.
4. Coverage score = supported claims divided by total claims.
5. Uncited claims are counted as unsupported.

## Abstention Evaluation
| Query Condition | Strategy Output | Expected Outcome |
| --- | --- | --- |
| Answerable | Provides supported answer | Correct |
| Answerable | Abstains | Incorrect |
| Unanswerable | Abstains | Correct |
| Unanswerable | Hallucinates answer | Incorrect |

## Retrieval Diagnostics
- `hit_rate_at_k` computed for configured K values (minimum K=5, optional K=10/20).
- `mrr` uses ranked retrieval list prior to generation.
- Hybrid retrieval diagnostics include per-retriever contribution annotations.

## Efficiency Metrics
- Latency measured wall-clock from query start to terminal output.
- Stage latencies persisted for rewrite, retrieval, rerank, generation, metrics.
- Cost computed using provider pricing snapshot captured at race start.
- If provider usage is unavailable, fallback estimator uses model tokenization metadata.

## Penalty Model
| Penalty | Trigger | Default Penalty |
| --- | --- | --- |
| Hallucination Penalty | Unsupported factual claims in non-abstain answer | Subtract 0.25 from cup quality score |
| Uncited Claim Penalty | Claims present without citation mapping when citations required | Subtract 0.10 from cup quality score |
| Budget Breach Penalty | Cost above hard cap in strict mode | Disqualify from Budget Cup |
| Latency Breach Penalty | Latency above hard cap in strict mode | Disqualify from Speed Cup |

## Aggregation Levels
1. Query scope: raw metric values.
2. Track scope: mean, median, and percentile summaries per track.
3. Strategy scope: weighted aggregate across all track queries.
4. Race scope: cross-strategy comparison outputs.

### Weighting Defaults
- Track-level aggregation weighted by query count.
- Strategy-level aggregation equal-weight across tracks by default for fairness across categories.
- Alternate weighting profiles allowed but must be recorded in race metadata.

## Confidence and Stability Treatment
- For ratio metrics, compute bootstrap confidence intervals per strategy per race.
- Report variance across reruns with identical configuration and seeds only when explicitly requested.
- Ranking stability indicator computed from pairwise strategy order agreement across reruns.

## Missing Data and Partial Runs
- Query runs with stage failure do not receive quality metrics unless fallback output exists.
- Efficiency metrics may still be recorded for failed runs.
- Aggregates must report denominator and missing count for each metric.

## Metric Registry Requirements
Each metric must have:
1. canonical name;
2. unit;
3. scope;
4. computation dependency list;
5. eligibility by cup;
6. handling policy for missing values.

## Cup-Specific Composite Scoring Inputs
| Cup | Primary Inputs | Secondary Inputs |
| --- | --- | --- |
| Accuracy Cup | grounded accuracy, faithfulness | retrieval diagnostics as tie-break |
| Budget Cup | grounded accuracy under cost cap | cost efficiency score |
| Speed Cup | grounded accuracy under latency cap | latency percentile performance |
| Robustness Cup | accuracy on adversarial track | failure rate and abstention correctness |

## Reproducibility Requirements
1. Metric code version identifier stored with every race.
2. Provider pricing snapshot version stored with race metadata.
3. Any heuristic evaluator model versions stored in race metadata.
4. Recomputed metrics must match prior values within documented numeric tolerance.

