from __future__ import annotations

from dataclasses import dataclass

from ragkart_domain.settings import settings


@dataclass
class CupPolicy:
    budget_cap_usd: float
    speed_cap_ms: int
    enforcement_mode: str


def default_policy() -> CupPolicy:
    return CupPolicy(
        budget_cap_usd=settings.budget_default_cap_usd,
        speed_cap_ms=settings.speed_default_cap_ms,
        enforcement_mode="strict",
    )


def _accuracy_score(avg_grounded: float, avg_faithfulness: float, penalties: dict[str, float]) -> float:
    base = (avg_grounded * settings.accuracy_weight_grounded) + (
        avg_faithfulness * settings.accuracy_weight_faithfulness
    )
    penalty_total = penalties.get("hallucination_penalty", 0.0) + penalties.get("uncited_claim_penalty", 0.0)
    return max(0.0, base - penalty_total)


def _handicap(cost: float, latency: float, policy: CupPolicy) -> dict[str, float]:
    cost_ratio = cost / policy.budget_cap_usd if policy.budget_cap_usd > 0 else 1.0
    latency_ratio = latency / policy.speed_cap_ms if policy.speed_cap_ms > 0 else 1.0
    resource_index = (cost_ratio + latency_ratio) / 2.0
    adjustment = 1.0
    if resource_index > 1.0:
        adjustment = max(0.75, 1.0 - ((resource_index - 1.0) * 0.1))
    elif resource_index < 1.0:
        adjustment = min(1.10, 1.0 + ((1.0 - resource_index) * 0.05))
    return {
        "resource_index": round(resource_index, 4),
        "adjustment_factor": round(adjustment, 4),
    }


def build_leaderboard_rows(
    strategy_rows: list[dict],
    cup: str,
    policy: CupPolicy,
    completion_threshold: float,
) -> list[dict]:
    rows = []
    for row in strategy_rows:
        completion_ratio = row.get("completion_ratio", 0.0)
        eligible = completion_ratio >= completion_threshold
        reason = None

        avg_grounded = row.get("avg_grounded_accuracy", 0.0)
        avg_faithfulness = row.get("avg_faithfulness_coverage", 0.0)
        avg_cost = row.get("avg_cost_estimate_usd", 0.0)
        p95_latency = row.get("p95_latency_ms", 0.0)

        penalties = {
            "hallucination_penalty": row.get("avg_hallucination_penalty", 0.0),
            "uncited_claim_penalty": row.get("avg_uncited_claim_penalty", 0.0),
        }

        if not eligible:
            reason = "completion_threshold_not_met"

        if cup == "budget" and policy.enforcement_mode == "strict" and avg_cost > policy.budget_cap_usd:
            eligible = False
            reason = "budget_cap_breach"

        if cup == "speed" and policy.enforcement_mode == "strict" and p95_latency > policy.speed_cap_ms:
            eligible = False
            reason = "speed_cap_breach"

        if cup == "robustness" and row.get("adversarial_coverage", 0.0) <= 0:
            eligible = False
            reason = "missing_adversarial_coverage"

        score = _accuracy_score(avg_grounded, avg_faithfulness, penalties)
        handicap = _handicap(avg_cost, p95_latency, policy)
        score = score * handicap["adjustment_factor"]

        if cup == "budget":
            score = score - max(0.0, avg_cost - policy.budget_cap_usd)
        elif cup == "speed":
            score = score - max(0.0, (p95_latency - policy.speed_cap_ms) / max(1, policy.speed_cap_ms))
        elif cup == "robustness":
            score = score * row.get("robustness_factor", 1.0)

        rows.append(
            {
                "strategy_version_id": row["strategy_version_id"],
                "score": round(max(0.0, score), 6),
                "eligible": eligible,
                "disqualification_reason": reason,
                "grounded_accuracy": round(avg_grounded, 6),
                "faithfulness_coverage": round(avg_faithfulness, 6),
                "cost_per_query": round(avg_cost, 6),
                "p95_latency_ms": round(p95_latency, 2),
                "penalties": penalties,
                "handicap": handicap,
                "hallucination_rate": row.get("hallucination_rate", 0.0),
            }
        )

    eligible_rows = [r for r in rows if r["eligible"]]
    ineligible_rows = [r for r in rows if not r["eligible"]]

    def sort_key(item: dict):
        return (
            -item["score"],
            -item["faithfulness_coverage"],
            item.get("hallucination_rate", 0.0),
            item["cost_per_query"],
            item["p95_latency_ms"],
            item["strategy_version_id"],
        )

    eligible_rows.sort(key=sort_key)
    ineligible_rows.sort(key=sort_key)

    ordered = eligible_rows + ineligible_rows
    for idx, item in enumerate(ordered, start=1):
        item["rank"] = idx
    return ordered