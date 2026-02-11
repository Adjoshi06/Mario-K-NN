# CLI Specification

## Purpose
Define the command-line interface contract for orchestrating races, inspecting results, and exporting reports in deterministic and scriptable workflows.

## CLI Identity
- Command root: `ragkart`
- Output modes: human-readable table and structured JSON.
- Non-interactive by default; prompts only when explicitly enabled.

## Global Flags
| Flag | Type | Required | Description |
| --- | --- | --- | --- |
| `--api-url` | String | No | Base URL for API service, default from environment |
| `--profile` | String | No | Named auth/config profile |
| `--output` | Enum | No | `table` or `json`, default `table` |
| `--request-id` | String | No | Caller-supplied correlation ID |
| `--timeout` | Integer | No | Request timeout in seconds |
| `--no-color` | Boolean | No | Disable ANSI output |
| `--verbose` | Boolean | No | Include diagnostic details |

## Command Groups
1. Strategy commands.
2. Dataset commands.
3. Race commands.
4. Leaderboard commands.
5. Replay commands.
6. Report commands.

## Strategy Commands
### `ragkart strategy validate`
Validate strategy DSL file(s) without persisting.

Inputs:
- One or more file paths or glob patterns.

Outputs:
- Validation result per file with normalized summary.

### `ragkart strategy register`
Validate and persist strategy version(s).

Inputs:
- One or more strategy files.
- Optional `--upsert` policy control.

Outputs:
- Registered `strategy_version_id` list.

### `ragkart strategy list`
List strategy versions with filters (owner, tags, version range).

## Dataset Commands
### `ragkart dataset register`
Register dataset version from source file and metadata.

### `ragkart dataset list`
List datasets and versions with query counts and hash metadata.

### `ragkart dataset inspect`
Show dataset version metadata, track definitions, and split compatibility.

## Race Commands
### `ragkart race start`
Create and queue a race.

Required inputs:
- dataset version reference.
- one or more strategy version references.
- split config or split manifest ID.
- seed.

Optional inputs:
- cup config overrides.
- budget/speed caps.
- robustness track toggle.

Outputs:
- `race_id`, initial status, queued task counts.

### `ragkart race status`
Show race-level and strategy-level progress and terminal outcomes.

### `ragkart race list`
List races with filters (status, date range, dataset, owner).

### `ragkart race cancel`
Request cancellation of pending/running race.

## Leaderboard Commands
### `ragkart leaderboard show`
Display standings for a cup.

Inputs:
- `--race-id` (required).
- `--cup` (`accuracy`, `budget`, `speed`, `robustness`).
- optional filters (`--eligible-only`, `--top-n`).

Outputs:
- ordered standings with score, penalties, handicaps, and key metrics.

## Replay Commands
### `ragkart replay show`
Display query-level replay for a strategy entry.

Inputs:
- `--race-id`, `--strategy-version-id`, and query selector.

Outputs:
- retrieved document ranks, reranker decisions, answer with citation mapping, failure reason labels.

## Report Commands
### `ragkart report generate`
Create report artifact bundle for race.

Inputs:
- `--race-id`.
- optional include/exclude sections.

Outputs:
- report artifact ID, output location, generation status.

### `ragkart report list`
List report artifacts and metadata.

## Output Envelope (JSON Mode)
All commands returning structured data must include:
1. `request_id`
2. `timestamp`
3. `status`
4. `data`
5. `warnings` (optional)
6. `errors` (optional)

## Exit Codes
| Exit Code | Meaning |
| --- | --- |
| 0 | Success |
| 1 | Generic error |
| 2 | Validation failure |
| 3 | Not found |
| 4 | Conflict |
| 5 | Unauthorized/forbidden |
| 6 | Timeout |
| 7 | Partial success |

## Determinism and Reproducibility Requirements
- CLI must expose seed and split manifest controls directly.
- Any defaulted deterministic parameter must be echoed in command output.
- Commands that start races must return immutable references used for reruns.

## Error Surface Requirements
- Human output: concise failure summary plus remediation hint.
- JSON output: machine-parsable error list with field-level details.
- Multiple validation errors should be returned together when possible.

