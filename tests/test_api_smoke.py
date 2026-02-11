from __future__ import annotations


def _auth(token: str):
    return {"Authorization": f"Bearer {token}", "X-Request-ID": "test-request"}


def _strategy_payload():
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
            "chunking": {"method": "fixed_tokens", "chunk_size": 128, "chunk_overlap": 16},
            "retrieval": {
                "mode": "hybrid",
                "top_k": 5,
                "bm25_weight": 0.5,
                "dense_weight": 0.5,
                "dense_model": "text-embedding-3-large",
            },
            "generation": {
                "provider": "openai",
                "model": "gpt-4o-mini",
                "max_output_tokens": 128,
                "citation_mode": "required",
            },
            "abstention": {"policy": "never"},
        },
    }


def _dataset_payload():
    return {
        "name": "demo-dataset",
        "owner": "qa",
        "version_label": "2026-02-11",
        "description": "fixture",
        "classification": "internal",
        "queries": [
            {
                "query_id": "01J00000000000000000000001",
                "question_text": "What color is the kart?",
                "gold_answer": "The kart is red.",
                "gold_citations": [
                    {
                        "source_doc_id": "doc-1",
                        "start_char": 0,
                        "end_char": 15,
                        "span_text_hash": "abc123",
                    }
                ],
                "is_answerable": True,
                "track_name": "core",
                "metadata": {
                    "documents": [
                        {"doc_id": "doc-1", "text": "The kart is red and very fast."},
                        {"doc_id": "doc-2", "text": "The track has many turns."},
                    ]
                },
            },
            {
                "query_id": "01J00000000000000000000002",
                "question_text": "What is the tire pressure?",
                "gold_answer": "Unknown from provided docs.",
                "gold_citations": [],
                "is_answerable": False,
                "track_name": "core",
                "metadata": {
                    "documents": [
                        {"doc_id": "doc-3", "text": "No tire pressure value is included."}
                    ]
                },
            },
        ],
    }


def test_api_end_to_end_flow(client):
    strategy_resp = client.post(
        "/api/v1/strategies",
        json={"payload": _strategy_payload(), "upsert": False},
        headers=_auth("admin-token"),
    )
    assert strategy_resp.status_code == 201
    strategy_version_id = strategy_resp.json()["data"]["strategy_version_id"]

    dataset_resp = client.post(
        "/api/v1/datasets",
        json=_dataset_payload(),
        headers=_auth("admin-token"),
    )
    assert dataset_resp.status_code == 201
    dataset_version_id = dataset_resp.json()["data"]["dataset_version_id"]

    split_resp = client.post(
        f"/api/v1/datasets/{dataset_version_id}/splits",
        json={
            "seed": 42,
            "split_config": {"train_ratio": 0.5, "validation_ratio": 0.0, "test_ratio": 0.5},
        },
        headers=_auth("admin-token"),
    )
    assert split_resp.status_code == 201
    split_manifest_id = split_resp.json()["data"]["split_manifest_id"]

    race_resp = client.post(
        "/api/v1/races",
        json={
            "dataset_version_id": dataset_version_id,
            "strategy_version_ids": [strategy_version_id],
            "seed": 42,
            "split_manifest_id": split_manifest_id,
            "cup_config": {
                "budget_cap_usd": 0.1,
                "speed_cap_ms": 10000,
                "enforcement_mode": "strict",
                "robustness_enabled": False,
            },
        },
        headers=_auth("operator-token"),
    )
    assert race_resp.status_code == 202
    race_id = race_resp.json()["data"]["race_id"]

    status_resp = client.get(f"/api/v1/races/{race_id}", headers=_auth("viewer-token"))
    assert status_resp.status_code == 200
    assert status_resp.json()["data"]["status"] in {"completed", "partial", "running", "pending"}

    leaderboard_resp = client.get(
        f"/api/v1/races/{race_id}/leaderboard?cup=accuracy",
        headers=_auth("viewer-token"),
    )
    assert leaderboard_resp.status_code == 200
    assert isinstance(leaderboard_resp.json()["data"]["items"], list)

    replays_resp = client.get(f"/api/v1/races/{race_id}/replays", headers=_auth("viewer-token"))
    assert replays_resp.status_code == 200
    replay_items = replays_resp.json()["data"]["items"]
    assert replay_items

    replay_detail = client.get(
        f"/api/v1/races/{race_id}/replays/{replay_items[0]['query_run_id']}",
        headers=_auth("viewer-token"),
    )
    assert replay_detail.status_code == 200

    report_resp = client.post(f"/api/v1/races/{race_id}/reports", json={}, headers=_auth("operator-token"))
    assert report_resp.status_code == 202

    reports_resp = client.get(f"/api/v1/races/{race_id}/reports", headers=_auth("viewer-token"))
    assert reports_resp.status_code == 200
    assert reports_resp.json()["data"]["items"]