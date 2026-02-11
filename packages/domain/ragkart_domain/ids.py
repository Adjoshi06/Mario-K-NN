from datetime import UTC, datetime

import ulid


def new_ulid() -> str:
    return str(ulid.new())


def utcnow() -> datetime:
    return datetime.now(UTC)