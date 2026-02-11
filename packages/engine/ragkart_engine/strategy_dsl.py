from __future__ import annotations

from copy import deepcopy
from typing import Any

from ragkart_domain.errors import SchemaValidationError, SemanticValidationError
from ragkart_domain.hashing import stable_hash

SUPPORTED_API_VERSION = "ragkart/v1"
SUPPORTED_KIND = "Strategy"


def _sorted(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _sorted(obj[k]) for k in sorted(obj.keys())}
    if isinstance(obj, list):
        return [_sorted(i) for i in obj]
    return obj


def _ensure(path: str, condition: bool, message: str) -> None:
    if not condition:
        raise SchemaValidationError(message, field=path)


def _semantic(path: str, condition: bool, message: str) -> None:
    if not condition:
        raise SemanticValidationError(message, field=path)


def apply_defaults(payload: dict[str, Any]) -> dict[str, Any]:
    data = deepcopy(payload)
    spec = data.setdefault("spec", {})

    spec.setdefault("reranker", {"enabled": False})
    spec.setdefault("query_rewrite", {"enabled": False, "policy": "none", "preserve_entities": True})
    spec.setdefault("diagnostics", {"trace_level": "standard"})

    generation = spec.setdefault("generation", {})
    generation.setdefault("temperature", 0)

    abstention = spec.setdefault("abstention", {})
    abstention.setdefault("policy", "never")

    budgets = spec.get("budgets")
    if budgets and "enforcement_mode" not in budgets:
        budgets["enforcement_mode"] = "warn"

    return data


def validate_strategy_payload(payload: dict[str, Any]) -> dict[str, Any]:
    _ensure("apiVersion", isinstance(payload.get("apiVersion"), str), "apiVersion is required")
    _ensure("kind", isinstance(payload.get("kind"), str), "kind is required")

    _semantic(
        "apiVersion",
        payload["apiVersion"] == SUPPORTED_API_VERSION,
        f"apiVersion must be {SUPPORTED_API_VERSION}",
    )
    _semantic("kind", payload["kind"] == SUPPORTED_KIND, f"kind must be {SUPPORTED_KIND}")

    metadata = payload.get("metadata")
    spec = payload.get("spec")
    _ensure("metadata", isinstance(metadata, dict), "metadata is required")
    _ensure("spec", isinstance(spec, dict), "spec is required")

    required_metadata = ["name", "strategy_id", "version", "owner"]
    for key in required_metadata:
        _ensure(f"metadata.{key}", bool(metadata.get(key)), f"metadata.{key} is required")

    required_spec = ["chunking", "retrieval", "generation", "abstention"]
    for key in required_spec:
        _ensure(f"spec.{key}", isinstance(spec.get(key), dict), f"spec.{key} is required")

    chunking = spec["chunking"]
    retrieval = spec["retrieval"]
    reranker = spec.get("reranker", {"enabled": False})
    rewrite = spec.get("query_rewrite", {"enabled": False})
    generation = spec["generation"]
    abstention = spec["abstention"]
    budgets = spec.get("budgets")

    _semantic(
        "spec.chunking.method",
        chunking.get("method") in {"fixed_tokens", "semantic", "sentence_window"},
        "chunking.method must be one of fixed_tokens, semantic, sentence_window",
    )
    if chunking.get("method") in {"fixed_tokens", "sentence_window"}:
        _ensure("spec.chunking.chunk_size", isinstance(chunking.get("chunk_size"), int), "chunk_size required")

    if chunking.get("chunk_overlap") is not None and chunking.get("chunk_size") is not None:
        _semantic(
            "spec.chunking.chunk_overlap",
            chunking["chunk_overlap"] < chunking["chunk_size"],
            "chunk_overlap must be less than chunk_size",
        )

    _semantic(
        "spec.retrieval.mode",
        retrieval.get("mode") in {"bm25", "dense", "hybrid"},
        "retrieval.mode must be bm25, dense, or hybrid",
    )
    _ensure("spec.retrieval.top_k", isinstance(retrieval.get("top_k"), int), "retrieval.top_k required")

    mode = retrieval.get("mode")
    if mode == "hybrid":
        _ensure("spec.retrieval.bm25_weight", retrieval.get("bm25_weight") is not None, "bm25_weight required")
        _ensure("spec.retrieval.dense_weight", retrieval.get("dense_weight") is not None, "dense_weight required")
        total = float(retrieval["bm25_weight"]) + float(retrieval["dense_weight"])
        _semantic("spec.retrieval.weights", abs(total - 1.0) <= 1e-9, "hybrid weights must sum to 1.0")

    if mode in {"dense", "hybrid"}:
        _ensure("spec.retrieval.dense_model", bool(retrieval.get("dense_model")), "dense_model required")

    if reranker.get("enabled"):
        _ensure("spec.reranker.provider", bool(reranker.get("provider")), "reranker.provider required")
        _ensure("spec.reranker.model", bool(reranker.get("model")), "reranker.model required")

    if rewrite.get("enabled"):
        _semantic(
            "spec.query_rewrite.policy",
            rewrite.get("policy") in {"none", "single_pass", "multi_query"},
            "query_rewrite.policy invalid",
        )
        if rewrite.get("policy") == "multi_query":
            _ensure(
                "spec.query_rewrite.max_rewrites",
                isinstance(rewrite.get("max_rewrites"), int) and rewrite.get("max_rewrites") > 0,
                "max_rewrites must be positive for multi_query",
            )

    _ensure("spec.generation.provider", bool(generation.get("provider")), "generation.provider required")
    _ensure("spec.generation.model", bool(generation.get("model")), "generation.model required")
    _ensure(
        "spec.generation.max_output_tokens",
        isinstance(generation.get("max_output_tokens"), int),
        "generation.max_output_tokens required",
    )
    _semantic(
        "spec.generation.citation_mode",
        generation.get("citation_mode") in {"required", "preferred", "off"},
        "generation.citation_mode invalid",
    )

    _semantic(
        "spec.abstention.policy",
        abstention.get("policy") in {"never", "threshold", "insufficient_evidence"},
        "abstention.policy invalid",
    )
    if abstention.get("policy") in {"threshold", "insufficient_evidence"}:
        _ensure(
            "spec.abstention.confidence_threshold",
            abstention.get("confidence_threshold") is not None,
            "confidence_threshold required",
        )

    if budgets:
        if budgets.get("enforcement_mode") is not None:
            _semantic(
                "spec.budgets.enforcement_mode",
                budgets["enforcement_mode"] in {"warn", "strict"},
                "enforcement_mode must be warn or strict",
            )

    return payload


def normalize_strategy_payload(payload: dict[str, Any]) -> dict[str, Any]:
    validated = validate_strategy_payload(payload)
    with_defaults = apply_defaults(validated)
    return _sorted(with_defaults)


def strategy_version_id(normalized: dict[str, Any]) -> str:
    metadata = normalized["metadata"]
    return f"{metadata['strategy_id']}:{metadata['version']}"


def strategy_config_hash(normalized: dict[str, Any]) -> str:
    return stable_hash(normalized)