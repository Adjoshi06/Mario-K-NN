from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from ragkart_domain.enums import CupName, DatasetClassification, EnforcementMode


class ErrorDetail(BaseModel):
    code: str
    message: str
    field: str | None = None
    retryable: bool = False


class ResponseEnvelope(BaseModel):
    request_id: str
    status: Literal["success", "error"]
    data: Any | None = None
    errors: list[ErrorDetail] | None = None
    warnings: list[str] | None = None
    timestamp: datetime


class CitationSpan(BaseModel):
    source_doc_id: str
    start_char: int
    end_char: int
    span_text_hash: str

    @model_validator(mode="after")
    def validate_bounds(self) -> "CitationSpan":
        if self.end_char <= self.start_char:
            raise ValueError("end_char must be greater than start_char")
        return self


class QueryInput(BaseModel):
    query_id: str | None = None
    question_text: str
    gold_answer: str
    gold_citations: list[CitationSpan]
    is_answerable: bool
    track_name: str
    metadata: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_citations(self) -> "QueryInput":
        if self.is_answerable and not self.gold_citations:
            raise ValueError("gold_citations must be non-empty for answerable queries")
        return self


class DatasetRegisterRequest(BaseModel):
    name: str
    owner: str
    version_label: str
    description: str | None = None
    classification: DatasetClassification = DatasetClassification.internal
    queries: list[QueryInput]


class DatasetSummary(BaseModel):
    dataset_id: str
    dataset_version_id: str
    name: str
    version_label: str
    content_hash: str
    query_count: int
    classification: DatasetClassification


class SplitConfig(BaseModel):
    train_ratio: float = 0.7
    validation_ratio: float = 0.15
    test_ratio: float = 0.15

    @model_validator(mode="after")
    def validate_ratios(self) -> "SplitConfig":
        total = self.train_ratio + self.validation_ratio + self.test_ratio
        if abs(total - 1.0) > 1e-6:
            raise ValueError("split ratios must sum to 1.0")
        return self


class SplitCreateRequest(BaseModel):
    seed: int
    split_config: SplitConfig


class SplitManifestResponse(BaseModel):
    split_manifest_id: str
    dataset_version_id: str
    seed: int
    split_config: SplitConfig
    manifest_hash: str
    manifest: dict[str, list[str]]


class StrategyValidateRequest(BaseModel):
    payload: dict[str, Any]
    strict: bool = True


class StrategyRegisterRequest(BaseModel):
    payload: dict[str, Any]
    upsert: bool = False


class StrategySummary(BaseModel):
    strategy_id: str
    strategy_version_id: str
    owner: str
    dsl_version: str
    config_hash: str


class CupPolicyOverrides(BaseModel):
    budget_cap_usd: float | None = None
    speed_cap_ms: int | None = None
    enforcement_mode: EnforcementMode = EnforcementMode.strict
    robustness_enabled: bool = False


class RaceCreateRequest(BaseModel):
    dataset_version_id: str
    strategy_version_ids: list[str] = Field(min_length=1)
    seed: int
    split_manifest_id: str | None = None
    split_config: SplitConfig | None = None
    cup_config: CupPolicyOverrides | None = None

    @model_validator(mode="after")
    def validate_split_input(self) -> "RaceCreateRequest":
        if not self.split_manifest_id and not self.split_config:
            raise ValueError("split_manifest_id or split_config is required")
        return self


class RaceStatusResponse(BaseModel):
    race_id: str
    dataset_version_id: str
    split_manifest_id: str
    seed: int
    status: str
    requested_by: str
    started_at: datetime | None
    ended_at: datetime | None
    created_at: datetime
    progress: dict[str, Any]


class LeaderboardQuery(BaseModel):
    cup: CupName
    eligible_only: bool = False
    top_n: int | None = None
    track_name: str | None = None


class ReplayView(BaseModel):
    query_run_id: str
    query_id: str
    strategy_version_id: str
    status: str
    query: str
    gold_answer: str
    gold_citations: list[dict[str, Any]]
    trace: dict[str, Any]
    metrics: dict[str, float]
    penalties: dict[str, float]


class ReportGenerateRequest(BaseModel):
    include_sections: list[str] | None = None
    exclude_sections: list[str] | None = None


class ReportSummary(BaseModel):
    report_artifact_id: str
    race_id: str
    status: str
    artifact_type: str
    location: str | None
    metadata: dict[str, Any] | None = None


class MetricSummary(BaseModel):
    race_id: str
    scope_type: str
    scope_id: str
    metric_name: str
    metric_value: float
    unit: str
    cup_context: str | None = None


class JSONOutputEnvelope(BaseModel):
    request_id: str
    timestamp: datetime
    status: str
    data: dict[str, Any] | list[Any] | None = None
    warnings: list[str] | None = None
    errors: list[dict[str, Any]] | None = None


class CupStanding(BaseModel):
    rank: int
    strategy_version_id: str
    score: float
    eligible: bool
    disqualification_reason: str | None = None
    grounded_accuracy: float | None = None
    faithfulness_coverage: float | None = None
    cost_per_query: float | None = None
    p95_latency_ms: float | None = None
    penalties: dict[str, float] = Field(default_factory=dict)
    handicap: dict[str, float] = Field(default_factory=dict)


class DatasetInspectResponse(BaseModel):
    dataset_version_id: str
    dataset_id: str
    name: str
    version_label: str
    content_hash: str
    query_count: int
    tracks: list[str]
    classification: DatasetClassification


class StrategyFilter(BaseModel):
    strategy_id: str | None = None
    owner: str | None = None
    tag: str | None = None
    limit: int = 50
    cursor: str | None = None

    @field_validator("limit")
    @classmethod
    def limit_bounds(cls, value: int) -> int:
        return max(1, min(200, value))


class RaceFilter(BaseModel):
    status: str | None = None
    dataset_version_id: str | None = None
    owner: str | None = None
    limit: int = 50
    cursor: str | None = None

    @field_validator("limit")
    @classmethod
    def race_limit_bounds(cls, value: int) -> int:
        return max(1, min(200, value))


class CostPricingSnapshot(BaseModel):
    version: str
    prices_per_1k_tokens: dict[str, Decimal]