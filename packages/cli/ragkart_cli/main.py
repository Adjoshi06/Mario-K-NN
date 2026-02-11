from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="RAG Kart CLI")
strategy_app = typer.Typer(help="Strategy commands")
dataset_app = typer.Typer(help="Dataset commands")
race_app = typer.Typer(help="Race commands")
leaderboard_app = typer.Typer(help="Leaderboard commands")
replay_app = typer.Typer(help="Replay commands")
report_app = typer.Typer(help="Report commands")

app.add_typer(strategy_app, name="strategy")
app.add_typer(dataset_app, name="dataset")
app.add_typer(race_app, name="race")
app.add_typer(leaderboard_app, name="leaderboard")
app.add_typer(replay_app, name="replay")
app.add_typer(report_app, name="report")

console = Console()


def _token_for_profile(profile: str) -> str:
    mapping = {
        "viewer": "viewer-token",
        "operator": "operator-token",
        "admin": "admin-token",
    }
    return mapping.get(profile, "viewer-token")


def _request(
    method: str,
    path: str,
    api_url: str,
    profile: str,
    request_id: str | None,
    timeout: int,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {_token_for_profile(profile)}",
    }
    if request_id:
        headers["X-Request-ID"] = request_id

    with httpx.Client(base_url=api_url, timeout=timeout) as client:
        response = client.request(method, path, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()


def _emit(data: dict[str, Any], output: str) -> None:
    if output == "json":
        console.print_json(json.dumps(data))
        return

    status = data.get("status")
    if status == "error":
        console.print(f"[red]Error[/red]: {data.get('errors')}")
        raise typer.Exit(code=1)

    body = data.get("data")
    if isinstance(body, list):
        table = Table(show_header=True, header_style="bold")
        keys = sorted({k for item in body for k in item.keys()}) if body else []
        for key in keys:
            table.add_column(key)
        for item in body:
            table.add_row(*[str(item.get(key, "")) for key in keys])
        console.print(table)
    elif isinstance(body, dict) and "items" in body and isinstance(body["items"], list):
        items = body["items"]
        table = Table(show_header=True, header_style="bold")
        keys = sorted({k for item in items for k in item.keys()}) if items else []
        for key in keys:
            table.add_column(key)
        for item in items:
            table.add_row(*[str(item.get(key, "")) for key in keys])
        console.print(table)
        if body.get("next_cursor"):
            console.print(f"next_cursor: {body['next_cursor']}")
    else:
        console.print_json(json.dumps(body))


def _global_options(
    api_url: str,
    profile: str,
    output: str,
    request_id: str | None,
    timeout: int,
):
    return {
        "api_url": api_url,
        "profile": profile,
        "output": output,
        "request_id": request_id,
        "timeout": timeout,
    }


@strategy_app.command("validate")
def strategy_validate(
    files: list[Path] = typer.Argument(...),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("viewer", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    for path in files:
        payload = json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else None
        if payload is None:
            import yaml

            payload = yaml.safe_load(path.read_text(encoding="utf-8"))
        result = _request(
            "POST",
            "/api/v1/strategies/validate",
            api_url,
            profile,
            request_id,
            timeout,
            {"payload": payload, "strict": True},
        )
        _emit(result, output)


@strategy_app.command("register")
def strategy_register(
    files: list[Path] = typer.Argument(...),
    upsert: bool = typer.Option(False, "--upsert"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("admin", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    for path in files:
        payload = json.loads(path.read_text(encoding="utf-8")) if path.suffix == ".json" else None
        if payload is None:
            import yaml

            payload = yaml.safe_load(path.read_text(encoding="utf-8"))
        result = _request(
            "POST",
            "/api/v1/strategies",
            api_url,
            profile,
            request_id,
            timeout,
            {"payload": payload, "upsert": upsert},
        )
        _emit(result, output)


@strategy_app.command("list")
def strategy_list(
    strategy_id: str | None = typer.Option(None, "--strategy-id"),
    owner: str | None = typer.Option(None, "--owner"),
    tag: str | None = typer.Option(None, "--tag"),
    limit: int = typer.Option(50, "--limit"),
    cursor: str | None = typer.Option(None, "--cursor"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("viewer", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    params = []
    if strategy_id:
        params.append(f"strategy_id={strategy_id}")
    if owner:
        params.append(f"owner={owner}")
    if tag:
        params.append(f"tag={tag}")
    params.append(f"limit={limit}")
    if cursor:
        params.append(f"cursor={cursor}")
    path = "/api/v1/strategies" + ("?" + "&".join(params) if params else "")
    result = _request("GET", path, api_url, profile, request_id, timeout)
    _emit(result, output)


@dataset_app.command("register")
def dataset_register(
    file: Path = typer.Option(..., "--file"),
    name: str = typer.Option(..., "--name"),
    owner: str = typer.Option(..., "--owner"),
    version_label: str = typer.Option(..., "--version-label"),
    description: str | None = typer.Option(None, "--description"),
    classification: str = typer.Option("internal", "--classification"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("admin", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(120, "--timeout"),
):
    lines = file.read_text(encoding="utf-8").splitlines()
    queries = [json.loads(line) for line in lines if line.strip()]
    payload = {
        "name": name,
        "owner": owner,
        "version_label": version_label,
        "description": description,
        "classification": classification,
        "queries": queries,
    }
    result = _request("POST", "/api/v1/datasets", api_url, profile, request_id, timeout, payload)
    _emit(result, output)


@dataset_app.command("list")
def dataset_list(
    limit: int = typer.Option(50, "--limit"),
    cursor: str | None = typer.Option(None, "--cursor"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("viewer", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    params = [f"limit={limit}"]
    if cursor:
        params.append(f"cursor={cursor}")
    result = _request(
        "GET",
        "/api/v1/datasets?" + "&".join(params),
        api_url,
        profile,
        request_id,
        timeout,
    )
    _emit(result, output)


@dataset_app.command("inspect")
def dataset_inspect(
    dataset_version_id: str = typer.Argument(...),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("viewer", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    result = _request(
        "GET",
        f"/api/v1/datasets/{dataset_version_id}",
        api_url,
        profile,
        request_id,
        timeout,
    )
    _emit(result, output)


@race_app.command("start")
def race_start(
    dataset_version_id: str = typer.Option(..., "--dataset-version-id"),
    strategy_version_ids: list[str] = typer.Option(..., "--strategy-version-id"),
    seed: int = typer.Option(..., "--seed"),
    split_manifest_id: str | None = typer.Option(None, "--split-manifest-id"),
    train_ratio: float = typer.Option(0.7, "--train-ratio"),
    validation_ratio: float = typer.Option(0.15, "--validation-ratio"),
    test_ratio: float = typer.Option(0.15, "--test-ratio"),
    budget_cap_usd: float | None = typer.Option(None, "--budget-cap-usd"),
    speed_cap_ms: int | None = typer.Option(None, "--speed-cap-ms"),
    enforcement_mode: str = typer.Option("strict", "--enforcement-mode"),
    robustness_enabled: bool = typer.Option(False, "--robustness-enabled"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("operator", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    payload: dict[str, Any] = {
        "dataset_version_id": dataset_version_id,
        "strategy_version_ids": strategy_version_ids,
        "seed": seed,
        "cup_config": {
            "budget_cap_usd": budget_cap_usd,
            "speed_cap_ms": speed_cap_ms,
            "enforcement_mode": enforcement_mode,
            "robustness_enabled": robustness_enabled,
        },
    }
    if split_manifest_id:
        payload["split_manifest_id"] = split_manifest_id
    else:
        payload["split_config"] = {
            "train_ratio": train_ratio,
            "validation_ratio": validation_ratio,
            "test_ratio": test_ratio,
        }

    result = _request("POST", "/api/v1/races", api_url, profile, request_id, timeout, payload)
    _emit(result, output)


@race_app.command("status")
def race_status(
    race_id: str = typer.Argument(...),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("viewer", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    result = _request("GET", f"/api/v1/races/{race_id}", api_url, profile, request_id, timeout)
    _emit(result, output)


@race_app.command("list")
def race_list(
    status_filter: str | None = typer.Option(None, "--status"),
    dataset_version_id: str | None = typer.Option(None, "--dataset-version-id"),
    owner: str | None = typer.Option(None, "--owner"),
    limit: int = typer.Option(50, "--limit"),
    cursor: str | None = typer.Option(None, "--cursor"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("viewer", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    params = [f"limit={limit}"]
    if status_filter:
        params.append(f"status={status_filter}")
    if dataset_version_id:
        params.append(f"dataset_version_id={dataset_version_id}")
    if owner:
        params.append(f"owner={owner}")
    if cursor:
        params.append(f"cursor={cursor}")
    result = _request("GET", "/api/v1/races?" + "&".join(params), api_url, profile, request_id, timeout)
    _emit(result, output)


@race_app.command("cancel")
def race_cancel(
    race_id: str = typer.Argument(...),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("operator", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    result = _request("POST", f"/api/v1/races/{race_id}/cancel", api_url, profile, request_id, timeout, {})
    _emit(result, output)


@leaderboard_app.command("show")
def leaderboard_show(
    race_id: str = typer.Option(..., "--race-id"),
    cup: str = typer.Option(..., "--cup"),
    eligible_only: bool = typer.Option(False, "--eligible-only"),
    top_n: int | None = typer.Option(None, "--top-n"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("viewer", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    params = [f"cup={cup}", f"eligible_only={str(eligible_only).lower()}"]
    if top_n is not None:
        params.append(f"top_n={top_n}")
    result = _request(
        "GET",
        f"/api/v1/races/{race_id}/leaderboard?" + "&".join(params),
        api_url,
        profile,
        request_id,
        timeout,
    )
    _emit(result, output)


@replay_app.command("show")
def replay_show(
    race_id: str = typer.Option(..., "--race-id"),
    strategy_version_id: str | None = typer.Option(None, "--strategy-version-id"),
    query_run_id: str | None = typer.Option(None, "--query-run-id"),
    failure_only: bool = typer.Option(False, "--failure-only"),
    track_name: str | None = typer.Option(None, "--track-name"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("viewer", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    if query_run_id:
        result = _request(
            "GET",
            f"/api/v1/races/{race_id}/replays/{query_run_id}",
            api_url,
            profile,
            request_id,
            timeout,
        )
        _emit(result, output)
        return

    params = [f"failure_only={str(failure_only).lower()}"]
    if strategy_version_id:
        params.append(f"strategy_version_id={strategy_version_id}")
    if track_name:
        params.append(f"track_name={track_name}")
    result = _request(
        "GET",
        f"/api/v1/races/{race_id}/replays?" + "&".join(params),
        api_url,
        profile,
        request_id,
        timeout,
    )
    _emit(result, output)


@report_app.command("generate")
def report_generate(
    race_id: str = typer.Option(..., "--race-id"),
    include_section: list[str] = typer.Option([], "--include-section"),
    exclude_section: list[str] = typer.Option([], "--exclude-section"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("operator", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    payload = {
        "include_sections": include_section or None,
        "exclude_sections": exclude_section or None,
    }
    result = _request(
        "POST",
        f"/api/v1/races/{race_id}/reports",
        api_url,
        profile,
        request_id,
        timeout,
        payload,
    )
    _emit(result, output)


@report_app.command("list")
def report_list(
    race_id: str = typer.Option(..., "--race-id"),
    api_url: str = typer.Option("http://localhost:8000", "--api-url"),
    profile: str = typer.Option("viewer", "--profile"),
    output: str = typer.Option("table", "--output"),
    request_id: str | None = typer.Option(None, "--request-id"),
    timeout: int = typer.Option(30, "--timeout"),
):
    result = _request("GET", f"/api/v1/races/{race_id}/reports", api_url, profile, request_id, timeout)
    _emit(result, output)


if __name__ == "__main__":
    app()