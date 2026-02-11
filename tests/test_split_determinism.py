from ragkart_engine.splitter import generate_split_manifest


def test_split_manifest_is_deterministic():
    query_ids = ["q3", "q1", "q2", "q4", "q5"]
    split_config = {"train_ratio": 0.6, "validation_ratio": 0.2, "test_ratio": 0.2}

    first = generate_split_manifest(query_ids, seed=123, split_config=split_config)
    second = generate_split_manifest(query_ids, seed=123, split_config=split_config)

    assert first.manifest_hash == second.manifest_hash
    assert first.manifest == second.manifest