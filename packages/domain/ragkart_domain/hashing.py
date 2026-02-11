import hashlib
import json
from typing import Any


def stable_json(data: Any) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def stable_hash(data: Any) -> str:
    payload = stable_json(data).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()