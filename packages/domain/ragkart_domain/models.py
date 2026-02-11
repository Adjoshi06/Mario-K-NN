from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from ragkart_domain.db import Base
from ragkart_domain.ids import new_ulid, utcnow


def json_type():
    # JSONB when available, JSON fallback for SQLite.
    return JSON().with_variant(JSONB, "postgresql")


class Dataset(Base):
    __tablename__ = "datasets"

    dataset_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    versions: Mapped[list[DatasetVersion]] = relationship("DatasetVersion", back_populates="dataset")


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"
    __table_args__ = (UniqueConstraint("content_hash", name="uq_dataset_versions_content_hash"),)

    dataset_version_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    dataset_id: Mapped[str] = mapped_column(ForeignKey("datasets.dataset_id"), nullable=False, index=True)
    version_label: Mapped[str] = mapped_column(String(128), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    query_count: Mapped[int] = mapped_column(Integer, nullable=False)
    classification: Mapped[str] = mapped_column(String(32), nullable=False, default="internal")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    dataset: Mapped[Dataset] = relationship("Dataset", back_populates="versions")
    tracks: Mapped[list[Track]] = relationship("Track", back_populates="dataset_version")


class Track(Base):
    __tablename__ = "tracks"
    __table_args__ = (UniqueConstraint("dataset_version_id", "track_name", name="uq_tracks_name"),)

    track_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    dataset_version_id: Mapped[str] = mapped_column(
        ForeignKey("dataset_versions.dataset_version_id"), nullable=False, index=True
    )
    track_name: Mapped[str] = mapped_column(String(128), nullable=False)

    dataset_version: Mapped[DatasetVersion] = relationship("DatasetVersion", back_populates="tracks")
    queries: Mapped[list[QueryExample]] = relationship("QueryExample", back_populates="track")


class QueryExample(Base):
    __tablename__ = "queries"

    query_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    dataset_version_id: Mapped[str] = mapped_column(
        ForeignKey("dataset_versions.dataset_version_id"), nullable=False, index=True
    )
    track_id: Mapped[str] = mapped_column(ForeignKey("tracks.track_id"), nullable=False, index=True)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    gold_answer: Mapped[str] = mapped_column(Text, nullable=False)
    gold_citations: Mapped[list] = mapped_column(json_type(), nullable=False)
    is_answerable: Mapped[bool] = mapped_column(Boolean, nullable=False)
    track_name: Mapped[str] = mapped_column(String(128), nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column("metadata", json_type(), nullable=True)

    track: Mapped[Track] = relationship("Track", back_populates="queries")


class Strategy(Base):
    __tablename__ = "strategies"

    strategy_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    owner: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    versions: Mapped[list[StrategyVersion]] = relationship("StrategyVersion", back_populates="strategy")


class StrategyVersion(Base):
    __tablename__ = "strategy_versions"
    __table_args__ = (UniqueConstraint("config_hash", name="uq_strategy_versions_config_hash"),)

    strategy_version_id: Mapped[str] = mapped_column(String(300), primary_key=True)
    strategy_id: Mapped[str] = mapped_column(ForeignKey("strategies.strategy_id"), nullable=False, index=True)
    dsl_version: Mapped[str] = mapped_column(String(64), nullable=False)
    normalized_config: Mapped[dict] = mapped_column(json_type(), nullable=False)
    config_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    strategy: Mapped[Strategy] = relationship("Strategy", back_populates="versions")


class SplitManifest(Base):
    __tablename__ = "split_manifests"

    split_manifest_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    dataset_version_id: Mapped[str] = mapped_column(
        ForeignKey("dataset_versions.dataset_version_id"), nullable=False, index=True
    )
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    split_config: Mapped[dict] = mapped_column(json_type(), nullable=False)
    manifest: Mapped[dict] = mapped_column(json_type(), nullable=False)
    manifest_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Race(Base):
    __tablename__ = "races"

    race_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    dataset_version_id: Mapped[str] = mapped_column(
        ForeignKey("dataset_versions.dataset_version_id"), nullable=False, index=True
    )
    split_manifest_id: Mapped[str] = mapped_column(
        ForeignKey("split_manifests.split_manifest_id"), nullable=False, index=True
    )
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    requested_by: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    cup_config: Mapped[dict | None] = mapped_column(json_type(), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    entries: Mapped[list[RaceStrategyEntry]] = relationship("RaceStrategyEntry", back_populates="race")


class RaceStrategyEntry(Base):
    __tablename__ = "race_strategy_entries"
    __table_args__ = (UniqueConstraint("race_id", "strategy_version_id", name="uq_race_strategy_pair"),)

    race_strategy_entry_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    race_id: Mapped[str] = mapped_column(ForeignKey("races.race_id"), nullable=False, index=True)
    strategy_version_id: Mapped[str] = mapped_column(
        ForeignKey("strategy_versions.strategy_version_id"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    completed_queries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_queries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    timed_out_queries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    race: Mapped[Race] = relationship("Race", back_populates="entries")
    query_runs: Mapped[list[QueryRun]] = relationship("QueryRun", back_populates="entry")


class QueryRun(Base):
    __tablename__ = "query_runs"
    __table_args__ = (
        UniqueConstraint("race_strategy_entry_id", "query_id", name="uq_query_run_unique"),
    )

    query_run_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    race_strategy_entry_id: Mapped[str] = mapped_column(
        ForeignKey("race_strategy_entries.race_strategy_entry_id"), nullable=False, index=True
    )
    query_id: Mapped[str] = mapped_column(ForeignKey("queries.query_id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    token_input: Mapped[int | None] = mapped_column(Integer, nullable=True)
    token_output: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_estimate_usd: Mapped[float] = mapped_column(Numeric(12, 6), nullable=False, default=0)
    raw_trace: Mapped[dict] = mapped_column(json_type(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    entry: Mapped[RaceStrategyEntry] = relationship("RaceStrategyEntry", back_populates="query_runs")


class MetricRecord(Base):
    __tablename__ = "metric_records"

    metric_record_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    race_id: Mapped[str] = mapped_column(ForeignKey("races.race_id"), nullable=False, index=True)
    scope_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    scope_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    metric_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    cup_context: Mapped[str | None] = mapped_column(String(64), nullable=True)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class CupResult(Base):
    __tablename__ = "cup_results"

    cup_result_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    race_id: Mapped[str] = mapped_column(ForeignKey("races.race_id"), nullable=False, index=True)
    cup_name: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    ranked_entries: Mapped[list] = mapped_column(json_type(), nullable=False)
    rule_version: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ReportArtifact(Base):
    __tablename__ = "report_artifacts"

    report_artifact_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    race_id: Mapped[str] = mapped_column(ForeignKey("races.race_id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True, default="pending")
    artifact_type: Mapped[str] = mapped_column(String(64), nullable=False, default="summary")
    location: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column("metadata", json_type(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    audit_event_id: Mapped[str] = mapped_column(String(26), primary_key=True, default=new_ulid)
    actor: Mapped[str] = mapped_column(String(255), nullable=False)
    action_type: Mapped[str] = mapped_column(String(128), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    payload: Mapped[dict | None] = mapped_column(json_type(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)