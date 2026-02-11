# League Rules and Cups

## Purpose
Define formal competition rules for strategy ranking, including cup eligibility, scoring, penalties, handicaps, and tie-breakers.

## Rule Versioning
- Every leaderboard result references a `rule_version`.
- Rule changes are immutable per completed race.
- Existing races are not retroactively rescored unless explicitly requested and tracked as a new result artifact.

## Cup Definitions
| Cup | Objective | Eligibility |
| --- | --- | --- |
| Accuracy Cup | Maximize grounded quality and faithfulness | All completed strategy entries |
| Budget Cup | Maximize quality while meeting cost caps | Entries that satisfy cost policy |
| Speed Cup | Maximize quality while meeting latency caps | Entries that satisfy latency policy |
| Robustness Cup | Maintain quality on adversarial track | Entries with adversarial track results |

## Cup Input Metrics
| Cup | Primary Score Inputs | Gate Conditions |
| --- | --- | --- |
| Accuracy | grounded accuracy, faithfulness coverage | Minimum completion threshold |
| Budget | constrained quality score, cost efficiency | `cost_per_query <= cap` in strict mode |
| Speed | constrained quality score, latency efficiency | `p95_latency <= cap` in strict mode |
| Robustness | adversarial grounded accuracy, abstention correctness | Required adversarial track coverage |

## Default Cup Policies
### Accuracy Cup
- Composite score: weighted blend of grounded accuracy and faithfulness.
- Hallucination and uncited claim penalties applied post-composition.

### Budget Cup
- Hard cap default: disqualify entries exceeding configured cost cap in strict mode.
- Soft cap option: allow scoring with proportional penalty multiplier.

### Speed Cup
- Hard cap default: disqualify entries exceeding configured latency cap in strict mode.
- Latency score uses percentile sensitivity to avoid outlier distortion.

### Robustness Cup
- Evaluates adversarial track scenarios (distractor docs, conflicting passages, prompt noise).
- Additional penalty for brittle behavior (high variance between normal and adversarial tracks).

## Handicap System
### Purpose
Enable fair comparisons when strategies use materially different resource budgets.

### Inputs
- Baseline cost target.
- Baseline latency target.
- Strategy observed cost and latency.

### Default Handicap Logic
1. Compute normalized resource index from cost and latency ratios versus targets.
2. Apply bounded adjustment factor to quality score.
3. Clamp adjustment range to prevent score inversion due to extreme resources.

### Guardrails
- Handicap cannot convert disqualified entry into eligible entry under strict caps.
- Handicap formula must be transparent and stored in result metadata.

## Penalty Enforcement
| Penalty Type | Scope | Enforcement |
| --- | --- | --- |
| Hallucination | Query-level and aggregate | Deduct fixed penalty from quality component |
| Uncited Claim | Query-level and aggregate | Deduct fixed penalty when citation mode requires evidence |
| Hard Budget Breach | Entry-level | Disqualify in Budget Cup strict mode |
| Hard Latency Breach | Entry-level | Disqualify in Speed Cup strict mode |

## Eligibility and Disqualification Rules
1. Entry must meet minimum query completion threshold (default 95%) to be cup-eligible.
2. Missing critical metrics disqualifies entry for cups requiring those metrics.
3. Disqualified entries remain visible with explicit reason codes.

## Tie-Break Order
1. Higher primary cup score.
2. Higher faithfulness coverage.
3. Lower hallucination rate.
4. Lower estimated cost per query.
5. Lower p95 latency.
6. Lexicographic strategy version ID (stable final tie-break).

## Robustness Track Specification
### Track Families
1. Distractor-heavy context.
2. Contradictory evidence sources.
3. Low-signal retrieval conditions.
4. Query perturbation/noise variants.

### Required Metadata
- Adversarial generator profile version.
- Perturbation type per query.
- Expected failure mode label.

## Season and Snapshot Semantics
- A race produces one snapshot per cup.
- A season can aggregate multiple races with same rule version and comparable dataset profile.
- Cross-race standings must record dataset and rule comparability constraints.

## Leaderboard Display Contract
Leaderboard rows must expose:
1. strategy version ID;
2. cup score and rank;
3. eligibility/disqualification status;
4. key metrics (accuracy, faithfulness, cost, latency);
5. penalty and handicap breakdown;
6. replay drill-down link reference.

