import pytest

from ragkart_domain.errors import SemanticValidationError
from ragkart_engine.strategy_dsl import normalize_strategy_payload, strategy_version_id


def _valid_payload():
    return {
        "apiVersion": "ragkart/v1",
        "kind": "Strategy",
        "metadata": {
            "name": "Baseline",
            "strategy_id": "baseline-hybrid",
            "version": "1.0.0",
            "owner": "qa",
        },
        "spec": {
            "chunking": {
                "method": "fixed_tokens",
                "chunk_size": 256,
                "chunk_overlap": 32,
            },
            "retrieval": {
                "mode": "hybrid",
                "top_k": 5,
                "bm25_weight": 0.4,
                "dense_weight": 0.6,
                "dense_model": "text-embedding-3-large",
            },
            "generation": {
                "provider": "openai",
                "model": "gpt-4o-mini",
                "max_output_tokens": 256,
                "citation_mode": "required",
            },
            "abstention": {
                "policy": "never",
            },
        },
    }


def test_normalize_strategy_adds_defaults_and_builds_version_id():
    payload = _valid_payload()
    normalized = normalize_strategy_payload(payload)

    assert normalized["spec"]["query_rewrite"]["enabled"] is False
    assert normalized["spec"]["reranker"]["enabled"] is False
    assert strategy_version_id(normalized) == "baseline-hybrid:1.0.0"


def test_invalid_hybrid_weight_sum_raises():
    payload = _valid_payload()
    payload["spec"]["retrieval"]["dense_weight"] = 0.7

    with pytest.raises(SemanticValidationError):
        normalize_strategy_payload(payload)