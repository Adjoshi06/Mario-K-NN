from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import Request


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def get_request_id(request: Request) -> str:
    return request.headers.get("X-Request-ID") or f"req-{int(datetime.now(UTC).timestamp() * 1000)}"


def ok(request_id: str, data: Any, warnings: list[str] | None = None) -> dict[str, Any]:
    return {
        "request_id": request_id,
        "status": "success",
        "data": data,
        "warnings": warnings,
        "timestamp": now_iso(),
    }


def err(
    request_id: str,
    code: str,
    message: str,
    field: str | None = None,
    retryable: bool = False,
    status_code: int = 400,
) -> tuple[dict[str, Any], int]:
    payload = {
        "request_id": request_id,
        "status": "error",
        "errors": [
            {
                "code": code,
                "message": message,
                "field": field,
                "retryable": retryable,
            }
        ],
        "timestamp": now_iso(),
    }
    return payload, status_code