from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import HTTPException

from ragkart_domain.errors import RAGKartError


def wrap_errors(func: Callable[..., Any]) -> Callable[..., Any]:
    async def inner(*args: Any, **kwargs: Any) -> Any:
        try:
            return await func(*args, **kwargs)
        except RAGKartError as exc:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": exc.code,
                    "message": exc.message,
                    "field": exc.field,
                    "retryable": exc.retryable,
                },
            ) from exc

    return inner