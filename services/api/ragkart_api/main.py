from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from sqlalchemy import and_, text
from sqlalchemy.orm import Session

from ragkart_api.auth import Actor, require_role
from ragkart_api.queueing import queue_client
from ragkart_api.response import get_request_id, ok
from ragkart_domain.db import Base, engine, get_db
from ragkart_domain.enums import CupName, EntryStatus, RaceStatus, Role, ScopeType
from ragkart_domain.errors import SchemaValidationError, SemanticValidationError, VersionConflictError
from ragkart_domain.hashing import stable_hash
from ragkart_domain.ids import new_ulid, utcnow
from ragkart_domain.models import (
    AuditEvent,
    CupResult,
    Dataset,
    DatasetVersion,
    MetricRecord,
    QueryExample,
    QueryRun,
    Race,
    RaceStrategyEntry,
    ReportArtifact,
    SplitManifest,
    Strategy,
    StrategyVersion,
    Track,
)
from ragkart_domain.schemas import (
    DatasetInspectResponse,
    DatasetRegisterRequest,
    RaceCreateRequest,
    ReportGenerateRequest,
    SplitCreateRequest,
    StrategyRegisterRequest,
    StrategyValidateRequest,
)
from ragkart_engine.splitter import generate_split_manifest
from ragkart_engine.strategy_dsl import normalize_strategy_payload, strategy_config_hash, strategy_version_id

app = FastAPI(title="RAG Kart API", version="0.1.0")

_IDEMPOTENCY_CACHE: dict[str, dict[str, Any]] = {}


def _audit(
    db: Session,
    actor: Actor | None,
    action_type: str,
    entity_type: str,
    entity_id: str,
    payload: dict | None = None,
) -> None:
    db.add(
        AuditEvent(
            actor=actor.subject if actor else "system",
            action_type=action_type,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload,
        )
    )


def _error_payload(
    request_id: str,
    code: str,
    message: str,
    field: str | None = None,
    retryable: bool = False,
) -> dict[str, Any]:
    return {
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
        "timestamp": datetime.now(UTC).isoformat(timespec="milliseconds"),
    }


def _raise_semantic_error(request_id: str, code: str, message: str, field: str | None = None) -> None:
    raise HTTPException(
        status_code=422,
        detail=_error_payload(request_id, code, message, field=field)["errors"],
    )


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)


@app.get("/api/v1/health/live")
def health_live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/health/ready")
def health_ready(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ready"}


@app.post("/api/v1/strategies/validate")
def validate_strategy(
    request: Request,
    payload: StrategyValidateRequest,
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    try:
        normalized = normalize_strategy_payload(payload.payload)
    except (SchemaValidationError, SemanticValidationError) as exc:
        _raise_semantic_error(request_id, exc.code, exc.message, field=exc.field)

    return ok(
        request_id,
        {
            "valid": True,
            "strategy_version_id": strategy_version_id(normalized),
            "config_hash": strategy_config_hash(normalized),
            "normalized": normalized,
        },
    )


@app.post("/api/v1/strategies", status_code=201)
def register_strategy(
    request: Request,
    payload: StrategyRegisterRequest,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_role(Role.admin)),
):
    request_id = get_request_id(request)
    try:
        normalized = normalize_strategy_payload(payload.payload)
    except (SchemaValidationError, SemanticValidationError) as exc:
        _raise_semantic_error(request_id, exc.code, exc.message, field=exc.field)

    metadata = normalized["metadata"]
    strategy_id = metadata["strategy_id"]
    version_id = strategy_version_id(normalized)
    config_hash = strategy_config_hash(normalized)

    strategy = db.query(Strategy).filter(Strategy.strategy_id == strategy_id).first()
    if not strategy:
        strategy = Strategy(
            strategy_id=strategy_id,
            name=metadata["name"],
            owner=metadata["owner"],
        )
        db.add(strategy)
        db.flush()

    existing = db.query(StrategyVersion).filter(StrategyVersion.strategy_version_id == version_id).first()
    if existing:
        if existing.config_hash != config_hash and not payload.upsert:
            raise HTTPException(
                status_code=409,
                detail=_error_payload(
                    request_id,
                    VersionConflictError.code,
                    "Version exists with different config hash; use upsert to override",
                )["errors"],
            )
        existing.normalized_config = normalized
        existing.config_hash = config_hash
        existing.dsl_version = normalized["apiVersion"]
        strategy_version = existing
    else:
        strategy_version = StrategyVersion(
            strategy_version_id=version_id,
            strategy_id=strategy_id,
            dsl_version=normalized["apiVersion"],
            normalized_config=normalized,
            config_hash=config_hash,
        )
        db.add(strategy_version)

    _audit(
        db,
        actor,
        "strategy.register",
        "strategy_version",
        version_id,
        {"strategy_id": strategy_id, "config_hash": config_hash},
    )
    db.commit()

    return ok(
        request_id,
        {
            "strategy_version_id": strategy_version.strategy_version_id,
            "strategy_id": strategy_id,
            "config_hash": strategy_version.config_hash,
        },
    )


@app.get("/api/v1/strategies")
def list_strategies(
    request: Request,
    strategy_id: str | None = None,
    owner: str | None = None,
    tag: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = None,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    query = db.query(StrategyVersion).order_by(StrategyVersion.created_at.desc(), StrategyVersion.strategy_version_id.desc())
    if strategy_id:
        query = query.filter(StrategyVersion.strategy_id == strategy_id)
    if owner:
        query = query.join(Strategy, Strategy.strategy_id == StrategyVersion.strategy_id).filter(Strategy.owner == owner)
    if tag:
        query = query.filter(StrategyVersion.normalized_config["metadata"]["tags"].contains([tag]))
    if cursor:
        query = query.filter(StrategyVersion.strategy_version_id < cursor)

    items = query.limit(limit + 1).all()
    has_next = len(items) > limit
    rows = items[:limit]
    data = []
    for row in rows:
        strategy = db.query(Strategy).filter(Strategy.strategy_id == row.strategy_id).first()
        data.append(
            {
                "strategy_version_id": row.strategy_version_id,
                "strategy_id": row.strategy_id,
                "owner": strategy.owner if strategy else None,
                "dsl_version": row.dsl_version,
                "config_hash": row.config_hash,
                "created_at": row.created_at,
            }
        )

    return ok(
        request_id,
        {
            "items": data,
            "next_cursor": rows[-1].strategy_version_id if has_next and rows else None,
        },
    )


@app.get("/api/v1/strategies/{strategy_version_id}")
def get_strategy(
    request: Request,
    strategy_version_id: str,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    row = db.query(StrategyVersion).filter(StrategyVersion.strategy_version_id == strategy_version_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Strategy version not found")
    return ok(
        request_id,
        {
            "strategy_version_id": row.strategy_version_id,
            "strategy_id": row.strategy_id,
            "dsl_version": row.dsl_version,
            "config_hash": row.config_hash,
            "normalized_config": row.normalized_config,
            "created_at": row.created_at,
        },
    )


@app.post("/api/v1/datasets", status_code=201)
def register_dataset(
    request: Request,
    payload: DatasetRegisterRequest,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_role(Role.admin)),
):
    request_id = get_request_id(request)
    dataset = db.query(Dataset).filter(Dataset.name == payload.name).first()
    if not dataset:
        dataset = Dataset(name=payload.name, description=payload.description, owner=payload.owner)
        db.add(dataset)
        db.flush()

    query_payloads = [item.model_dump(mode="json") for item in payload.queries]
    content_hash = stable_hash(
        {
            "dataset": payload.name,
            "version_label": payload.version_label,
            "queries": sorted(query_payloads, key=lambda item: item.get("query_id") or item["question_text"]),
        }
    )

    version = DatasetVersion(
        dataset_id=dataset.dataset_id,
        version_label=payload.version_label,
        content_hash=content_hash,
        query_count=len(payload.queries),
        classification=payload.classification.value,
    )
    db.add(version)
    db.flush()

    tracks: dict[str, Track] = {}
    for q in payload.queries:
        track = tracks.get(q.track_name)
        if not track:
            track = Track(dataset_version_id=version.dataset_version_id, track_name=q.track_name)
            db.add(track)
            db.flush()
            tracks[q.track_name] = track
        db.add(
            QueryExample(
                query_id=q.query_id or new_ulid(),
                dataset_version_id=version.dataset_version_id,
                track_id=track.track_id,
                question_text=q.question_text,
                gold_answer=q.gold_answer,
                gold_citations=[c.model_dump(mode="json") for c in q.gold_citations],
                is_answerable=q.is_answerable,
                track_name=q.track_name,
                metadata_json=q.metadata,
            )
        )

    _audit(
        db,
        actor,
        "dataset.register",
        "dataset_version",
        version.dataset_version_id,
        {"content_hash": content_hash, "query_count": len(payload.queries)},
    )
    db.commit()

    return ok(
        request_id,
        {
            "dataset_id": dataset.dataset_id,
            "dataset_version_id": version.dataset_version_id,
            "name": dataset.name,
            "version_label": version.version_label,
            "content_hash": version.content_hash,
            "query_count": version.query_count,
            "classification": version.classification,
        },
    )


@app.get("/api/v1/datasets")
def list_datasets(
    request: Request,
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = None,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    query = db.query(DatasetVersion).order_by(DatasetVersion.created_at.desc(), DatasetVersion.dataset_version_id.desc())
    if cursor:
        query = query.filter(DatasetVersion.dataset_version_id < cursor)
    rows = query.limit(limit + 1).all()
    has_next = len(rows) > limit
    rows = rows[:limit]

    items = []
    for row in rows:
        dataset = db.query(Dataset).filter(Dataset.dataset_id == row.dataset_id).first()
        items.append(
            {
                "dataset_id": row.dataset_id,
                "dataset_version_id": row.dataset_version_id,
                "name": dataset.name if dataset else None,
                "version_label": row.version_label,
                "content_hash": row.content_hash,
                "query_count": row.query_count,
                "classification": row.classification,
            }
        )

    return ok(
        request_id,
        {"items": items, "next_cursor": rows[-1].dataset_version_id if has_next and rows else None},
    )


@app.get("/api/v1/datasets/{dataset_version_id}")
def inspect_dataset(
    request: Request,
    dataset_version_id: str,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    version = db.query(DatasetVersion).filter(DatasetVersion.dataset_version_id == dataset_version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="Dataset version not found")
    dataset = db.query(Dataset).filter(Dataset.dataset_id == version.dataset_id).first()
    tracks = db.query(Track).filter(Track.dataset_version_id == dataset_version_id).order_by(Track.track_name).all()
    response = DatasetInspectResponse(
        dataset_version_id=version.dataset_version_id,
        dataset_id=version.dataset_id,
        name=dataset.name if dataset else "",
        version_label=version.version_label,
        content_hash=version.content_hash,
        query_count=version.query_count,
        tracks=[t.track_name for t in tracks],
        classification=version.classification,
    )
    return ok(request_id, response.model_dump(mode="json"))


@app.post("/api/v1/datasets/{dataset_version_id}/splits", status_code=201)
def create_split(
    request: Request,
    dataset_version_id: str,
    payload: SplitCreateRequest,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_role(Role.admin)),
):
    request_id = get_request_id(request)
    version = db.query(DatasetVersion).filter(DatasetVersion.dataset_version_id == dataset_version_id).first()
    if not version:
        raise HTTPException(status_code=404, detail="Dataset version not found")
    query_ids = [
        row.query_id
        for row in db.query(QueryExample.query_id)
        .filter(QueryExample.dataset_version_id == dataset_version_id)
        .order_by(QueryExample.query_id)
        .all()
    ]
    split = generate_split_manifest(query_ids, payload.seed, payload.split_config.model_dump(mode="json"))
    existing = (
        db.query(SplitManifest)
        .filter(
            SplitManifest.dataset_version_id == dataset_version_id,
            SplitManifest.seed == payload.seed,
            SplitManifest.manifest_hash == split.manifest_hash,
        )
        .first()
    )
    manifest = existing
    if not manifest:
        manifest = SplitManifest(
            dataset_version_id=dataset_version_id,
            seed=payload.seed,
            split_config=payload.split_config.model_dump(mode="json"),
            manifest=split.manifest,
            manifest_hash=split.manifest_hash,
        )
        db.add(manifest)
        db.flush()

    _audit(
        db,
        actor,
        "split.create",
        "split_manifest",
        manifest.split_manifest_id,
        {"manifest_hash": manifest.manifest_hash},
    )
    db.commit()

    return ok(
        request_id,
        {
            "split_manifest_id": manifest.split_manifest_id,
            "dataset_version_id": manifest.dataset_version_id,
            "seed": manifest.seed,
            "split_config": manifest.split_config,
            "manifest": manifest.manifest,
            "manifest_hash": manifest.manifest_hash,
        },
    )


@app.get("/api/v1/splits/{split_manifest_id}")
def get_split(
    request: Request,
    split_manifest_id: str,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    manifest = db.query(SplitManifest).filter(SplitManifest.split_manifest_id == split_manifest_id).first()
    if not manifest:
        raise HTTPException(status_code=404, detail="Split manifest not found")
    return ok(
        request_id,
        {
            "split_manifest_id": manifest.split_manifest_id,
            "dataset_version_id": manifest.dataset_version_id,
            "seed": manifest.seed,
            "split_config": manifest.split_config,
            "manifest": manifest.manifest,
            "manifest_hash": manifest.manifest_hash,
        },
    )


@app.post("/api/v1/races", status_code=202)
def create_race(
    request: Request,
    payload: RaceCreateRequest,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_role(Role.operator)),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    request_id = get_request_id(request)
    if idempotency_key and idempotency_key in _IDEMPOTENCY_CACHE:
        return ok(request_id, _IDEMPOTENCY_CACHE[idempotency_key])

    dataset_version = db.query(DatasetVersion).filter(DatasetVersion.dataset_version_id == payload.dataset_version_id).first()
    if not dataset_version:
        raise HTTPException(status_code=404, detail="dataset_version_id not found")

    for strategy_version_id in payload.strategy_version_ids:
        if (
            db.query(StrategyVersion)
            .filter(StrategyVersion.strategy_version_id == strategy_version_id)
            .first()
            is None
        ):
            raise HTTPException(status_code=404, detail=f"strategy version not found: {strategy_version_id}")

    split_manifest_id = payload.split_manifest_id
    if not split_manifest_id:
        query_ids = [
            row.query_id
            for row in db.query(QueryExample.query_id)
            .filter(QueryExample.dataset_version_id == payload.dataset_version_id)
            .order_by(QueryExample.query_id)
            .all()
        ]
        split = generate_split_manifest(query_ids, payload.seed, payload.split_config.model_dump(mode="json"))
        manifest = SplitManifest(
            dataset_version_id=payload.dataset_version_id,
            seed=payload.seed,
            split_config=payload.split_config.model_dump(mode="json"),
            manifest=split.manifest,
            manifest_hash=split.manifest_hash,
        )
        db.add(manifest)
        db.flush()
        split_manifest_id = manifest.split_manifest_id
    else:
        if db.query(SplitManifest).filter(SplitManifest.split_manifest_id == split_manifest_id).first() is None:
            raise HTTPException(status_code=404, detail="split manifest not found")

    race = Race(
        dataset_version_id=payload.dataset_version_id,
        split_manifest_id=split_manifest_id,
        seed=payload.seed,
        requested_by=actor.subject,
        status=RaceStatus.pending.value,
        cup_config=payload.cup_config.model_dump(mode="json") if payload.cup_config else None,
    )
    db.add(race)
    db.flush()

    for strategy_version_id in payload.strategy_version_ids:
        db.add(
            RaceStrategyEntry(
                race_id=race.race_id,
                strategy_version_id=strategy_version_id,
                status=EntryStatus.pending.value,
            )
        )

    _audit(
        db,
        actor,
        "race.create",
        "race",
        race.race_id,
        {
            "dataset_version_id": payload.dataset_version_id,
            "split_manifest_id": split_manifest_id,
            "strategy_version_ids": payload.strategy_version_ids,
            "seed": payload.seed,
        },
    )
    db.commit()

    queue_client.enqueue("ragkart_worker.jobs.run_race_job", race.race_id, request_id)

    result = {
        "race_id": race.race_id,
        "status": race.status,
        "dataset_version_id": race.dataset_version_id,
        "split_manifest_id": race.split_manifest_id,
        "queued_task_count": len(payload.strategy_version_ids),
        "seed": race.seed,
    }
    if idempotency_key:
        _IDEMPOTENCY_CACHE[idempotency_key] = result
    return ok(request_id, result)


@app.get("/api/v1/races")
def list_races(
    request: Request,
    status_filter: str | None = Query(default=None, alias="status"),
    dataset_version_id: str | None = None,
    owner: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = None,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    query = db.query(Race).order_by(Race.created_at.desc(), Race.race_id.desc())
    if status_filter:
        query = query.filter(Race.status == status_filter)
    if dataset_version_id:
        query = query.filter(Race.dataset_version_id == dataset_version_id)
    if owner:
        query = query.filter(Race.requested_by == owner)
    if cursor:
        query = query.filter(Race.race_id < cursor)

    rows = query.limit(limit + 1).all()
    has_next = len(rows) > limit
    rows = rows[:limit]
    items = []
    for row in rows:
        strategy_count = db.query(RaceStrategyEntry).filter(RaceStrategyEntry.race_id == row.race_id).count()
        items.append(
            {
                "race_id": row.race_id,
                "dataset_version_id": row.dataset_version_id,
                "strategy_count": strategy_count,
                "status": row.status,
                "started_at": row.started_at,
                "ended_at": row.ended_at,
                "requested_by": row.requested_by,
            }
        )
    return ok(request_id, {"items": items, "next_cursor": rows[-1].race_id if has_next and rows else None})


@app.get("/api/v1/races/{race_id}")
def get_race(
    request: Request,
    race_id: str,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    race = db.query(Race).filter(Race.race_id == race_id).first()
    if not race:
        raise HTTPException(status_code=404, detail="Race not found")
    entries = db.query(RaceStrategyEntry).filter(RaceStrategyEntry.race_id == race_id).all()
    progress = {
        "strategy_entries": len(entries),
        "completed_queries": sum(item.completed_queries for item in entries),
        "failed_queries": sum(item.failed_queries for item in entries),
        "timed_out_queries": sum(item.timed_out_queries for item in entries),
        "entry_statuses": [
            {
                "race_strategy_entry_id": item.race_strategy_entry_id,
                "strategy_version_id": item.strategy_version_id,
                "status": item.status,
                "completed_queries": item.completed_queries,
                "failed_queries": item.failed_queries,
                "timed_out_queries": item.timed_out_queries,
                "error_summary": item.error_summary,
            }
            for item in entries
        ],
    }
    return ok(
        request_id,
        {
            "race_id": race.race_id,
            "dataset_version_id": race.dataset_version_id,
            "split_manifest_id": race.split_manifest_id,
            "seed": race.seed,
            "status": race.status,
            "requested_by": race.requested_by,
            "started_at": race.started_at,
            "ended_at": race.ended_at,
            "created_at": race.created_at,
            "progress": progress,
        },
    )


@app.post("/api/v1/races/{race_id}/cancel", status_code=202)
def cancel_race(
    request: Request,
    race_id: str,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_role(Role.operator)),
):
    request_id = get_request_id(request)
    race = db.query(Race).filter(Race.race_id == race_id).first()
    if not race:
        raise HTTPException(status_code=404, detail="Race not found")
    if race.status in {RaceStatus.completed.value, RaceStatus.failed.value, RaceStatus.cancelled.value}:
        raise HTTPException(status_code=409, detail="Race already terminal")

    race.status = RaceStatus.cancelled.value
    race.ended_at = utcnow()
    _audit(db, actor, "race.cancel", "race", race.race_id)
    db.commit()
    return ok(request_id, {"race_id": race.race_id, "status": race.status})


@app.get("/api/v1/races/{race_id}/metrics")
def race_metrics(
    request: Request,
    race_id: str,
    scope_type: str | None = None,
    strategy_version_id: str | None = None,
    track_name: str | None = None,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    query = db.query(MetricRecord).filter(MetricRecord.race_id == race_id)
    if scope_type:
        query = query.filter(MetricRecord.scope_type == scope_type)
    if strategy_version_id:
        query = query.filter(MetricRecord.scope_id == strategy_version_id)
    rows = query.order_by(MetricRecord.computed_at.desc()).all()

    if track_name:
        race = db.query(Race).filter(Race.race_id == race_id).first()
        if race:
            query_ids = {
                row.query_id
                for row in db.query(QueryExample.query_id)
                .filter(QueryExample.dataset_version_id == race.dataset_version_id)
                .filter(QueryExample.track_name == track_name)
                .all()
            }
            rows = [row for row in rows if row.scope_id in query_ids]

    return ok(
        request_id,
        {
            "items": [
                {
                    "race_id": row.race_id,
                    "scope_type": row.scope_type,
                    "scope_id": row.scope_id,
                    "metric_name": row.metric_name,
                    "metric_value": row.metric_value,
                    "unit": row.unit,
                    "cup_context": row.cup_context,
                    "computed_at": row.computed_at,
                }
                for row in rows
            ]
        },
    )


@app.get("/api/v1/races/{race_id}/leaderboard")
def race_leaderboard(
    request: Request,
    race_id: str,
    cup: CupName,
    eligible_only: bool = False,
    top_n: int | None = None,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    cup_result = db.query(CupResult).filter(and_(CupResult.race_id == race_id, CupResult.cup_name == cup.value)).first()
    if not cup_result:
        return ok(request_id, {"race_id": race_id, "cup": cup.value, "items": []})

    rows = list(cup_result.ranked_entries)
    if eligible_only:
        rows = [item for item in rows if item.get("eligible")]
    if top_n is not None:
        rows = rows[: max(0, top_n)]

    return ok(
        request_id,
        {
            "race_id": race_id,
            "cup": cup.value,
            "rule_version": cup_result.rule_version,
            "items": rows,
        },
    )


@app.get("/api/v1/races/{race_id}/replays")
def list_replays(
    request: Request,
    race_id: str,
    strategy_version_id: str | None = None,
    track_name: str | None = None,
    failure_only: bool = False,
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = None,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    entry_ids_query = db.query(RaceStrategyEntry.race_strategy_entry_id).filter(RaceStrategyEntry.race_id == race_id)
    if strategy_version_id:
        entry_ids_query = entry_ids_query.filter(RaceStrategyEntry.strategy_version_id == strategy_version_id)
    entry_ids = [row.race_strategy_entry_id for row in entry_ids_query.all()]

    query = db.query(QueryRun).filter(QueryRun.race_strategy_entry_id.in_(entry_ids) if entry_ids else False)
    if failure_only:
        query = query.filter(QueryRun.status.in_(["stage_failed", "timeout"]))
    if cursor:
        query = query.filter(QueryRun.query_run_id < cursor)

    rows = query.order_by(QueryRun.created_at.desc(), QueryRun.query_run_id.desc()).limit(limit + 1).all()
    has_next = len(rows) > limit
    rows = rows[:limit]
    items = []
    for row in rows:
        entry = db.query(RaceStrategyEntry).filter(RaceStrategyEntry.race_strategy_entry_id == row.race_strategy_entry_id).first()
        query_row = db.query(QueryExample).filter(QueryExample.query_id == row.query_id).first()
        if track_name and query_row and query_row.track_name != track_name:
            continue
        items.append(
            {
                "query_run_id": row.query_run_id,
                "query_id": row.query_id,
                "strategy_version_id": entry.strategy_version_id if entry else None,
                "status": row.status,
                "track_name": query_row.track_name if query_row else None,
                "latency_ms": row.latency_ms,
                "cost_estimate_usd": float(row.cost_estimate_usd),
                "created_at": row.created_at,
            }
        )
    return ok(request_id, {"items": items, "next_cursor": rows[-1].query_run_id if has_next and rows else None})


@app.get("/api/v1/races/{race_id}/replays/{query_run_id}")
def get_replay(
    request: Request,
    race_id: str,
    query_run_id: str,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    query_run = db.query(QueryRun).filter(QueryRun.query_run_id == query_run_id).first()
    if not query_run:
        raise HTTPException(status_code=404, detail="Query run not found")
    entry = (
        db.query(RaceStrategyEntry)
        .filter(
            RaceStrategyEntry.race_strategy_entry_id == query_run.race_strategy_entry_id,
            RaceStrategyEntry.race_id == race_id,
        )
        .first()
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Replay not found in race")
    query_row = db.query(QueryExample).filter(QueryExample.query_id == query_run.query_id).first()

    metrics = (
        db.query(MetricRecord)
        .filter(
            MetricRecord.race_id == race_id,
            MetricRecord.scope_type == ScopeType.query.value,
            MetricRecord.scope_id == query_run.query_id,
        )
        .all()
    )
    metric_map = {item.metric_name: float(item.metric_value) for item in metrics}
    penalties = {
        "hallucination_penalty": metric_map.get("hallucination_penalty", 0.0),
        "uncited_claim_penalty": metric_map.get("uncited_claim_penalty", 0.0),
    }

    return ok(
        request_id,
        {
            "query_run_id": query_run.query_run_id,
            "query_id": query_run.query_id,
            "strategy_version_id": entry.strategy_version_id,
            "status": query_run.status,
            "query": query_row.question_text if query_row else None,
            "gold_answer": query_row.gold_answer if query_row else None,
            "gold_citations": query_row.gold_citations if query_row else None,
            "trace": query_run.raw_trace,
            "metrics": metric_map,
            "penalties": penalties,
        },
    )


@app.post("/api/v1/races/{race_id}/reports", status_code=202)
def generate_report(
    request: Request,
    race_id: str,
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    actor: Actor = Depends(require_role(Role.operator)),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    request_id = get_request_id(request)
    race = db.query(Race).filter(Race.race_id == race_id).first()
    if not race:
        raise HTTPException(status_code=404, detail="Race not found")

    cache_key = f"report:{idempotency_key}" if idempotency_key else None
    if cache_key and cache_key in _IDEMPOTENCY_CACHE:
        return ok(request_id, _IDEMPOTENCY_CACHE[cache_key])

    artifact = ReportArtifact(
        race_id=race_id,
        status="pending",
        artifact_type="summary",
        metadata_json={"include_sections": payload.include_sections, "exclude_sections": payload.exclude_sections},
    )
    db.add(artifact)
    db.flush()
    _audit(db, actor, "report.generate", "report_artifact", artifact.report_artifact_id, {"race_id": race_id})
    db.commit()

    queue_client.enqueue("ragkart_worker.jobs.generate_report_job", race_id, artifact.report_artifact_id)
    result = {"report_artifact_id": artifact.report_artifact_id, "race_id": race_id, "status": artifact.status}
    if cache_key:
        _IDEMPOTENCY_CACHE[cache_key] = result
    return ok(request_id, result)


@app.get("/api/v1/races/{race_id}/reports")
def list_reports(
    request: Request,
    race_id: str,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    rows = db.query(ReportArtifact).filter(ReportArtifact.race_id == race_id).order_by(ReportArtifact.created_at.desc()).all()
    return ok(
        request_id,
        {
            "items": [
                {
                    "report_artifact_id": row.report_artifact_id,
                    "race_id": row.race_id,
                    "status": row.status,
                    "artifact_type": row.artifact_type,
                    "location": row.location,
                    "metadata": row.metadata_json,
                    "created_at": row.created_at,
                }
                for row in rows
            ]
        },
    )


@app.get("/api/v1/reports/{report_artifact_id}")
def get_report(
    request: Request,
    report_artifact_id: str,
    db: Session = Depends(get_db),
    _actor: Actor = Depends(require_role(Role.viewer)),
):
    request_id = get_request_id(request)
    row = db.query(ReportArtifact).filter(ReportArtifact.report_artifact_id == report_artifact_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Report artifact not found")
    return ok(
        request_id,
        {
            "report_artifact_id": row.report_artifact_id,
            "race_id": row.race_id,
            "status": row.status,
            "artifact_type": row.artifact_type,
            "location": row.location,
            "metadata": row.metadata_json,
            "created_at": row.created_at,
        },
    )
