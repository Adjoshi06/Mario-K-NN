from enum import Enum


class Role(str, Enum):
    viewer = "viewer"
    operator = "operator"
    admin = "admin"


class RaceStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    partial = "partial"


class EntryStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    partial = "partial"


class QueryRunStatus(str, Enum):
    completed = "completed"
    stage_failed = "stage_failed"
    timeout = "timeout"
    abstained = "abstained"


class ScopeType(str, Enum):
    query = "query"
    track = "track"
    strategy = "strategy"
    race = "race"


class CupName(str, Enum):
    accuracy = "accuracy"
    budget = "budget"
    speed = "speed"
    robustness = "robustness"


class Currency(str, Enum):
    usd = "USD"


class EnforcementMode(str, Enum):
    warn = "warn"
    strict = "strict"


class DatasetClassification(str, Enum):
    public = "public"
    internal = "internal"
    restricted = "restricted"