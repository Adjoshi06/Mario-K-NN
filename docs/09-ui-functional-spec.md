# UI Functional Specification

## Purpose
Define functional requirements for the dashboard MVP that supports race monitoring, leaderboard analysis, and replay diagnostics.

## Product Surface
- Primary surface: web dashboard.
- Secondary surface: CLI for automation and power users.
- MVP focus: utility and transparency over visual polish.

## Information Architecture
1. Race List
2. Race Detail
3. Leaderboard View
4. Replay Explorer
5. Report Artifacts
6. Strategy and Dataset Catalog (read-first in MVP)

## Page-Level Requirements
### Race List
- Show races with filters: status, dataset, date range, owner.
- Display key columns: race ID, dataset version, strategy count, status, start/end time.
- Support pagination and saved filter state in URL.

### Race Detail
- Header: race metadata and progress status.
- Progress panel: per-strategy completion and failure counts.
- Quick actions: open leaderboard, open replay explorer, generate report.

### Leaderboard View
- Cup selector: Accuracy, Budget, Speed, Robustness.
- Table columns:
  - rank
  - strategy version
  - cup score
  - grounded accuracy
  - faithfulness
  - cost per query
  - p95 latency
  - penalties/handicap indicators
- Filter toggles: eligible only, top N, track filter.

### Replay Explorer
- Left panel: query list with search and failure-only filter.
- Main panel tabs:
  - Query and gold references
  - Retrieval ranking
  - Reranker decisions
  - Final answer and citations
  - Metric and penalty summary
- Required ability to compare two strategies on same query.

### Report Artifacts
- List generated reports with status, creation time, and artifact type.
- Trigger report generation from race detail context.

## Core User Flows
### Flow 1: Choose winning strategy under budget
1. User opens completed race.
2. Switches to Budget Cup leaderboard.
3. Filters to eligible entries.
4. Opens top candidate replay samples for failure inspection.
5. Exports report artifact.

### Flow 2: Debug strategy regression
1. User opens race detail.
2. Sorts by worst-performing track.
3. Opens replay for failing query.
4. Identifies retrieval miss or citation failure stage.
5. Records strategy change hypothesis.

## UI State Model
| State Type | Required Behavior |
| --- | --- |
| Loading | Skeleton or spinner with context label |
| Empty | Clear explanation and next action suggestion |
| Partial Data | Render available sections with warning banner |
| Error | Non-blocking error card with retry action |
| Stale | Timestamp and refresh affordance |

## Data Refresh and Consistency
- Poll race status while race is active.
- Stop polling at terminal state.
- Leaderboard and replay reads are eventually consistent within configured window.
- Show "last updated" timestamp on race and leaderboard views.

## Filtering and Search Requirements
- Consistent filter UX across race list, leaderboard, and replay list.
- Filter state encoded in URL query string for shareability.
- Strategy and track filters must use canonical IDs, not display names.

## Accessibility Requirements
1. Keyboard navigable controls and tables.
2. Visible focus states.
3. Sufficient contrast for text and status badges.
4. Semantic headings and landmark regions.
5. Screen-reader friendly table labeling.

## Responsive Requirements
- Desktop-first for dense leaderboard tables.
- Mobile behavior:
  - stacked card layout for leaderboard rows;
  - collapsible replay sections;
  - sticky filter drawer.

## UI Telemetry Requirements
- Track page views and key actions:
  - race opened
  - cup switched
  - replay viewed
  - report generated
- Include race ID and strategy context in telemetry payloads.

## Error Handling Requirements
- Dependency error states must differentiate API unavailability vs resource not found.
- Retry options for transient failures.
- Clear indication when data is partial due to race incompleteness.

## MVP Exclusions
- No user-generated annotations in replay.
- No real-time collaborative editing.
- No external user management UI.

