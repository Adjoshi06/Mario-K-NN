from __future__ import annotations

import random
from dataclasses import dataclass

from ragkart_domain.hashing import stable_hash


@dataclass(frozen=True)
class SplitResult:
    manifest: dict[str, list[str]]
    manifest_hash: str


def generate_split_manifest(query_ids: list[str], seed: int, split_config: dict[str, float]) -> SplitResult:
    ordered = sorted(query_ids)
    rng = random.Random(seed)
    rng.shuffle(ordered)

    train_ratio = split_config.get("train_ratio", 0.7)
    validation_ratio = split_config.get("validation_ratio", 0.15)
    test_ratio = split_config.get("test_ratio", 0.15)
    total = train_ratio + validation_ratio + test_ratio
    if abs(total - 1.0) > 1e-6:
        raise ValueError("Split ratios must sum to 1.0")

    n = len(ordered)
    train_n = int(n * train_ratio)
    val_n = int(n * validation_ratio)
    test_n = n - train_n - val_n

    manifest = {
        "train": ordered[:train_n],
        "validation": ordered[train_n : train_n + val_n],
        "test": ordered[train_n + val_n : train_n + val_n + test_n],
    }
    manifest_hash = stable_hash(
        {
            "query_ids_sorted": sorted(query_ids),
            "seed": seed,
            "split_config": split_config,
            "manifest": manifest,
        }
    )

    return SplitResult(manifest=manifest, manifest_hash=manifest_hash)