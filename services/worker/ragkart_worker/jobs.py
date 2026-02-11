from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from ragkart_domain.db import SessionLocal
from ragkart_domain.enums import CupName, EntryStatus, RaceStatus, ScopeType
from ragkart_domain.ids import utcnow
from ragkart_domain.models import (
    CupResult,
    MetricRecord,
    QueryExample,
    QueryRun,
    Race,
    RaceStrategyEntry,
    ReportArtifact,
    SplitManifest,
    StrategyVersion,
)
from ragkart_domain.settings import settings
from ragkart_engine.pipeline import QueryExecutionInput, execute_query
from ragkart_league.scoring import build_leaderboard_rows, default_policy
from ragkart_metrics.compute import aggregate_strategy_metrics, compute_penalties, compute_query_metrics


def _query_to_input(query: QueryExample) -> QueryExecutionInput:
    return QueryExecutionInput(
        query_id=query.query_id,
        question_text=query.question_text,
        gold_answer=query.gold_answer,
        gold_citations=query.gold_citations,
        is_answerable=query.is_answerable,
        metadata=query.metadata_json,
    )


def _query_dict(query: QueryExample) -> dict:
    return {
        "query_id": query.query_id,
        "question_text": query.question_text,
        "gold_answer": query.gold_answer,
        "gold_citations": query.gold_citations,
        "is_answerable": query.is_answerable,
        "track_name": query.track_name,
        "metadata": query.metadata_json,
    }


def _store_metric_records(db, race_id: str, scope_type: str, scope_id: str, metrics: dict[str, float]) -> None:
    unit_map = {
        "latency_ms": "ms",
        "p95_latency_ms": "ms",
        "cost_estimate_usd": "usd",
        "avg_cost_estimate_usd": "usd",
        "token_input": "count",
        "token_output": "count",
    }
    for name, value in metrics.items():
        record = MetricRecord(
            race_id=race_id,
            scope_type=scope_type,
            scope_id=scope_id,
            metric_name=name,
            metric_value=float(value),
            unit=unit_map.get(name, "ratio"),
        )
        db.add(record)


def _fetch_strategy_rows(db, race: Race) -> list[dict]:
    rows = []
    entries = (
        db.query(RaceStrategyEntry)
        .filter(RaceStrategyEntry.race_id == race.race_id)
        .order_by(RaceStrategyEntry.strategy_version_id)
        .all()
    )

    for entry in entries:
        query_runs = (
            db.query(QueryRun).filter(QueryRun.race_strategy_entry_id == entry.race_strategy_entry_id).all()
        )
        query_ids = [qr.query_id for qr in query_runs]
        metrics = (
            db.query(MetricRecord)
            .filter(
                MetricRecord.race_id == race.race_id,
                MetricRecord.scope_type == ScopeType.query.value,
                MetricRecord.scope_id.in_(query_ids) if query_ids else False,
            )
            .all()
            if query_ids
            else []
        )

        metric_map: dict[str, list[float]] = defaultdict(list)
        for metric in metrics:
            metric_map[metric.metric_name].append(float(metric.metric_value))

        completion_ratio = 0.0
        total = len(query_runs)
        if total > 0:
            completed = len([qr for qr in query_runs if qr.status in {"completed", "abstained"}])
            completion_ratio = completed / total

        rows.append(
            {
                "strategy_version_id": entry.strategy_version_id,
                "avg_grounded_accuracy": mean(metric_map.get("grounded_accuracy", [0.0])),
                "avg_faithfulness_coverage": mean(metric_map.get("faithfulness_coverage", [0.0])),
                "avg_cost_estimate_usd": mean(metric_map.get("cost_estimate_usd", [0.0])),
                "p95_latency_ms": sorted(metric_map.get("latency_ms", [0.0]))[
                    max(0, int(len(metric_map.get("latency_ms", [0.0])) * 0.95) - 1)
                ],
                "avg_hallucination_penalty": mean(metric_map.get("hallucination_penalty", [0.0])),
                "avg_uncited_claim_penalty": mean(metric_map.get("uncited_claim_penalty", [0.0])),
                "hallucination_rate": mean(metric_map.get("hallucination_penalty", [0.0])) / max(
                    0.0001, settings.hallucination_penalty
                ),
                "completion_ratio": completion_ratio,
                "adversarial_coverage": mean(metric_map.get("adversarial_track_flag", [0.0])),
                "robustness_factor": 1.0,
            }
        )

    return rows


def _cup_policy_from_race(race: Race):
    policy = default_policy()
    if race.cup_config:
        if race.cup_config.get("budget_cap_usd") is not None:
            policy.budget_cap_usd = float(race.cup_config["budget_cap_usd"])
        if race.cup_config.get("speed_cap_ms") is not None:
            policy.speed_cap_ms = int(race.cup_config["speed_cap_ms"])
        if race.cup_config.get("enforcement_mode"):
            policy.enforcement_mode = race.cup_config["enforcement_mode"]
    return policy


def _compute_cups(db, race: Race) -> None:
    strategy_rows = _fetch_strategy_rows(db, race)
    policy = _cup_policy_from_race(race)

    for cup in (CupName.accuracy, CupName.budget, CupName.speed, CupName.robustness):
        rows = build_leaderboard_rows(
            strategy_rows,
            cup=cup.value,
            policy=policy,
            completion_threshold=settings.cup_completion_threshold,
        )
        existing = (
            db.query(CupResult)
            .filter(CupResult.race_id == race.race_id, CupResult.cup_name == cup.value)
            .first()
        )
        if existing:
            existing.ranked_entries = rows
            existing.rule_version = "v1"
        else:
            db.add(
                CupResult(
                    race_id=race.race_id,
                    cup_name=cup.value,
                    ranked_entries=rows,
                    rule_version="v1",
                )
            )
    db.commit()


def run_race_job(race_id: str, request_id: str | None = None) -> None:
    db = SessionLocal()
    try:
        race = db.query(Race).filter(Race.race_id == race_id).first()
        if not race:
            return

        if race.status in {RaceStatus.cancelled.value, RaceStatus.completed.value, RaceStatus.failed.value}:
            return

        race.status = RaceStatus.running.value
        race.started_at = race.started_at or utcnow()
        db.commit()

        manifest = db.query(SplitManifest).filter(SplitManifest.split_manifest_id == race.split_manifest_id).first()
        if not manifest:
            race.status = RaceStatus.failed.value
            race.ended_at = utcnow()
            db.commit()
            return

        query_ids = manifest.manifest.get("test") or []
        if not query_ids:
            query_ids = manifest.manifest.get("train", []) + manifest.manifest.get("validation", [])
        query_ids = sorted(query_ids)

        entries = (
            db.query(RaceStrategyEntry)
            .filter(RaceStrategyEntry.race_id == race.race_id)
            .order_by(RaceStrategyEntry.strategy_version_id)
            .all()
        )

        for entry in entries:
            entry.status = EntryStatus.running.value
            db.commit()

            strategy_version = (
                db.query(StrategyVersion)
                .filter(StrategyVersion.strategy_version_id == entry.strategy_version_id)
                .first()
            )
            if not strategy_version:
                entry.status = EntryStatus.failed.value
                entry.error_summary = "Missing strategy version"
                db.commit()
                continue

            per_entry_metrics = []
            completed = 0
            failed = 0
            timed_out = 0

            for query_id in query_ids:
                query = db.query(QueryExample).filter(QueryExample.query_id == query_id).first()
                if not query:
                    continue

                existing = (
                    db.query(QueryRun)
                    .filter(
                        QueryRun.race_strategy_entry_id == entry.race_strategy_entry_id,
                        QueryRun.query_id == query.query_id,
                    )
                    .first()
                )
                if existing:
                    continue

                q_input = _query_to_input(query)
                output = execute_query(q_input, strategy_version.normalized_config)

                query_run = QueryRun(
                    race_strategy_entry_id=entry.race_strategy_entry_id,
                    query_id=query.query_id,
                    status=output.status,
                    latency_ms=output.latency_ms,
                    token_input=output.token_input,
                    token_output=output.token_output,
                    cost_estimate_usd=output.cost_estimate_usd,
                    raw_trace=output.trace,
                )
                db.add(query_run)
                db.flush()

                metrics = compute_query_metrics(_query_dict(query), output.trace, output.status)
                penalties = compute_penalties(_query_dict(query), output.trace)
                metrics_with_penalties = {**metrics, **penalties}
                if query.track_name.lower().startswith("adversarial"):
                    metrics_with_penalties["adversarial_track_flag"] = 1.0
                else:
                    metrics_with_penalties["adversarial_track_flag"] = 0.0

                _store_metric_records(
                    db,
                    race.race_id,
                    ScopeType.query.value,
                    query.query_id,
                    metrics_with_penalties,
                )
                per_entry_metrics.append(metrics_with_penalties)

                if output.status in {"completed", "abstained"}:
                    completed += 1
                elif output.status == "timeout":
                    timed_out += 1
                else:
                    failed += 1

            aggregate = aggregate_strategy_metrics(per_entry_metrics)
            aggregate["completion_ratio"] = completed / max(1, len(query_ids))
            aggregate["failed_queries"] = float(failed)
            aggregate["timed_out_queries"] = float(timed_out)
            _store_metric_records(
                db,
                race.race_id,
                ScopeType.strategy.value,
                entry.strategy_version_id,
                aggregate,
            )

            entry.completed_queries = completed
            entry.failed_queries = failed
            entry.timed_out_queries = timed_out
            entry.status = EntryStatus.completed.value if failed == 0 else EntryStatus.partial.value
            db.commit()

        _compute_cups(db, race)

        statuses = {item.status for item in entries}
        if statuses == {EntryStatus.completed.value}:
            race.status = RaceStatus.completed.value
        elif RaceStatus.failed.value in statuses:
            race.status = RaceStatus.failed.value
        else:
            race.status = RaceStatus.partial.value
        race.ended_at = utcnow()
        db.commit()
    finally:
        db.close()


def generate_report_job(race_id: str, report_artifact_id: str) -> None:
    db = SessionLocal()
    try:
        artifact = db.query(ReportArtifact).filter(ReportArtifact.report_artifact_id == report_artifact_id).first()
        race = db.query(Race).filter(Race.race_id == race_id).first()
        if not artifact or not race:
            return

        artifact.status = "running"
        db.commit()

        reports_dir = settings.reports_path
        reports_dir.mkdir(parents=True, exist_ok=True)

        cups = db.query(CupResult).filter(CupResult.race_id == race_id).all()
        metrics = db.query(MetricRecord).filter(MetricRecord.race_id == race_id).all()

        metric_summary = defaultdict(dict)
        for metric in metrics:
            if metric.scope_type == "strategy":
                metric_summary[metric.scope_id][metric.metric_name] = float(metric.metric_value)

        md_lines = [f"# RAG Kart Report: {race_id}", "", f"Status: {race.status}", ""]
        md_lines.append("## Strategy Metric Summary")
        for strategy_id, values in sorted(metric_summary.items()):
            md_lines.append(f"- {strategy_id}")
            for name, value in sorted(values.items()):
                md_lines.append(f"  - {name}: {value}")
        md_lines.append("")
        md_lines.append("## Cup Results")
        for cup in cups:
            md_lines.append(f"### {cup.cup_name.title()} Cup")
            for row in cup.ranked_entries:
                md_lines.append(
                    f"- Rank {row['rank']} {row['strategy_version_id']} score={row['score']} eligible={row['eligible']}"
                )
            md_lines.append("")

        md_path = reports_dir / f"{report_artifact_id}.md"
        json_path = reports_dir / f"{report_artifact_id}.json"

        md_path.write_text("\n".join(md_lines), encoding="utf-8")
        json_path.write_text(
            json.dumps(
                {
                    "race_id": race_id,
                    "status": race.status,
                    "metrics": metric_summary,
                    "cups": {cup.cup_name: cup.ranked_entries for cup in cups},
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        artifact.status = "completed"
        artifact.location = str(md_path)
        artifact.metadata_json = {"json_path": str(json_path)}
        db.commit()
    except Exception as exc:  # pragma: no cover
        artifact = db.query(ReportArtifact).filter(ReportArtifact.report_artifact_id == report_artifact_id).first()
        if artifact:
            artifact.status = "failed"
            artifact.metadata_json = {"error": str(exc)}
            db.commit()
    finally:
        db.close()