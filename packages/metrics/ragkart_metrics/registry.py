from dataclasses import dataclass


@dataclass(frozen=True)
class MetricDefinition:
    name: str
    unit: str
    scope: str
    dependencies: tuple[str, ...]
    eligible_cups: tuple[str, ...]
    missing_policy: str


METRIC_REGISTRY = {
    "grounded_accuracy": MetricDefinition(
        name="grounded_accuracy",
        unit="ratio",
        scope="query",
        dependencies=("answer", "gold_answer", "citations"),
        eligible_cups=("accuracy", "budget", "speed", "robustness"),
        missing_policy="omit",
    ),
    "faithfulness_coverage": MetricDefinition(
        name="faithfulness_coverage",
        unit="ratio",
        scope="query",
        dependencies=("claims", "citations", "gold_citations"),
        eligible_cups=("accuracy", "budget", "speed", "robustness"),
        missing_policy="omit",
    ),
    "abstention_correctness": MetricDefinition(
        name="abstention_correctness",
        unit="ratio",
        scope="query",
        dependencies=("is_answerable", "abstain"),
        eligible_cups=("robustness", "accuracy"),
        missing_policy="omit",
    ),
    "hit_rate_at_k": MetricDefinition(
        name="hit_rate_at_k",
        unit="ratio",
        scope="query",
        dependencies=("retrieval", "gold_citations"),
        eligible_cups=("accuracy",),
        missing_policy="zero",
    ),
    "mrr": MetricDefinition(
        name="mrr",
        unit="ratio",
        scope="query",
        dependencies=("retrieval", "gold_citations"),
        eligible_cups=("accuracy",),
        missing_policy="zero",
    ),
    "latency_ms": MetricDefinition(
        name="latency_ms",
        unit="ms",
        scope="query",
        dependencies=("usage",),
        eligible_cups=("speed", "budget", "accuracy", "robustness"),
        missing_policy="omit",
    ),
    "cost_estimate_usd": MetricDefinition(
        name="cost_estimate_usd",
        unit="usd",
        scope="query",
        dependencies=("usage",),
        eligible_cups=("budget", "speed", "accuracy", "robustness"),
        missing_policy="omit",
    ),
}