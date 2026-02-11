from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Any

from ragkart_domain.settings import settings


def _normalize_text(text: str) -> str:
    return " ".join(text.lower().strip().split())


def _claims(answer_text: str) -> list[str]:
    parts = [part.strip() for part in answer_text.replace(";", ".").split(".")]
    return [part for part in parts if part]


def compute_query_metrics(query: dict[str, Any], trace: dict[str, Any], status: str) -> dict[str, float]:
    answer_payload = trace.get("answer", {})
    answer_text = answer_payload.get("answer_text", "")
    citations = answer_payload.get("citations", []) or []
    retrieval = trace.get("retrieval_candidates", []) or []
    abstention = trace.get("abstention", {})
    usage = trace.get("usage", {})

    gold_answer = query["gold_answer"]
    gold_citations = query["gold_citations"]
    is_answerable = bool(query["is_answerable"])

    grounded_match = 1.0 if _normalize_text(answer_text) == _normalize_text(gold_answer) else 0.0

    gold_ids = {item["source_doc_id"] for item in gold_citations}
    cited_ids = {item.get("source_doc_id") for item in citations if item.get("source_doc_id")}
    citation_overlap = len(gold_ids.intersection(cited_ids))

    claim_list = _claims(answer_text)
    supported_claims = 0
    if claim_list:
        if citation_overlap > 0:
            supported_claims = len(claim_list)
        elif not is_answerable and abstention.get("abstain"):
            supported_claims = len(claim_list)
    faithfulness = (supported_claims / len(claim_list)) if claim_list else 1.0

    hit_rank = None
    for candidate in retrieval:
        if candidate.get("doc_id") in gold_ids:
            hit_rank = int(candidate.get("rank", 0))
            break

    hit_rate_at_k = 1.0 if hit_rank is not None else 0.0
    mrr = (1.0 / hit_rank) if hit_rank else 0.0

    abstain = bool(abstention.get("abstain"))
    abstention_correctness = 1.0 if ((not is_answerable and abstain) or (is_answerable and not abstain)) else 0.0

    metrics = {
        "grounded_accuracy": grounded_match,
        "faithfulness_coverage": faithfulness,
        "abstention_correctness": abstention_correctness,
        "hit_rate_at_k": hit_rate_at_k,
        "mrr": mrr,
        "latency_ms": float(usage.get("latency_ms", 0)),
        "cost_estimate_usd": float(usage.get("cost_estimate_usd", 0)),
        "token_input": float(usage.get("token_input", 0)),
        "token_output": float(usage.get("token_output", 0)),
    }

    if status in {"stage_failed", "timeout"}:
        metrics["grounded_accuracy"] = 0.0
        metrics["faithfulness_coverage"] = 0.0

    return metrics


def compute_penalties(query: dict[str, Any], trace: dict[str, Any]) -> dict[str, float]:
    answer_payload = trace.get("answer", {})
    answer_text = answer_payload.get("answer_text", "")
    citations = answer_payload.get("citations", []) or []
    cited_ids = {item.get("source_doc_id") for item in citations if item.get("source_doc_id")}
    gold_ids = {item["source_doc_id"] for item in query["gold_citations"]}

    hallucination_penalty = 0.0
    if query["is_answerable"] and _normalize_text(answer_text) != _normalize_text(query["gold_answer"]):
        hallucination_penalty = settings.hallucination_penalty

    uncited_penalty = 0.0
    citation_required = trace.get("answer", {}).get("citation_mode", "required") == "required"
    if citation_required and query["is_answerable"] and not cited_ids.intersection(gold_ids):
        uncited_penalty = settings.uncited_penalty

    return {
        "hallucination_penalty": hallucination_penalty,
        "uncited_claim_penalty": uncited_penalty,
    }


def aggregate_strategy_metrics(query_metrics: list[dict[str, float]]) -> dict[str, float]:
    if not query_metrics:
        return {}

    keys = set().union(*(m.keys() for m in query_metrics))
    out = {}
    for key in keys:
        values = [item[key] for item in query_metrics if key in item]
        if not values:
            continue
        out[f"avg_{key}"] = float(mean(values))

    latencies = sorted(item.get("latency_ms", 0.0) for item in query_metrics)
    if latencies:
        p95_idx = max(0, int(len(latencies) * 0.95) - 1)
        out["p95_latency_ms"] = float(latencies[p95_idx])

    return out


def aggregate_track_metrics(
    query_metrics: list[dict[str, float]],
    track_names: list[str],
) -> dict[str, dict[str, float]]:
    by_track: dict[str, list[dict[str, float]]] = defaultdict(list)
    for metric, track in zip(query_metrics, track_names, strict=False):
        by_track[track].append(metric)

    result = {}
    for track, values in by_track.items():
        result[track] = aggregate_strategy_metrics(values)
    return result