# Observability and Operations

## Purpose
Define required telemetry, service-level objectives, and operational procedures to keep race execution reliable and debuggable.

## Observability Objectives
1. Track race progress and failure causes in near real time.
2. Correlate API requests to worker tasks and query traces.
3. Detect degradations in quality, latency, and cost behavior.
4. Support incident response with actionable diagnostics.

## Telemetry Model
### Logging
- Structured JSON logs for API and worker.
- Required fields:
  - timestamp
  - service name
  - log level
  - request ID
  - race ID (when applicable)
  - strategy version ID (when applicable)
  - query run ID (when applicable)
  - event name
  - error code and stack summary for failures

### Metrics
| Metric Group | Examples |
| --- | --- |
| API performance | request rate, p95 latency, error rate by endpoint |
| Worker throughput | queued jobs, running jobs, completion rate |
| Race health | race duration, completion ratio, failure ratio |
| Provider behavior | timeout rate, retry rate, token usage |
| Data quality | missing metrics count, replay completeness ratio |

### Tracing
- Distributed trace context propagated from API to worker task execution.
- Span hierarchy minimum:
  - race orchestration span
  - query execution span
  - stage spans (rewrite, retrieval, rerank, generation, evaluation)

## SLOs and Alerts
| SLO | Target | Alert Threshold |
| --- | --- | --- |
| API availability | >= 99.5% monthly | below 99.0% |
| Leaderboard read p95 latency | <= 300 ms | above 500 ms sustained |
| Race execution success rate | >= 97% completed or partial with declared caveats | below 95% |
| Replay completeness | 100% for completed query runs | below 99% |

## Operational Dashboards
1. API health dashboard.
2. Queue and worker throughput dashboard.
3. Race lifecycle dashboard.
4. Provider dependency dashboard.
5. Data integrity dashboard.

## Incident Severity Model
| Severity | Description | Example |
| --- | --- | --- |
| SEV-1 | Critical service outage or data corruption risk | API unavailable, widespread write failures |
| SEV-2 | Major degradation with partial user impact | race backlog growth and timeout spikes |
| SEV-3 | Localized issue or non-critical defect | one endpoint intermittent errors |

## Runbooks
### Race Backlog Runbook
1. Verify queue depth and worker concurrency.
2. Inspect provider timeout/error rates.
3. Scale worker concurrency within resource limits.
4. Pause new race submissions if backlog growth persists.
5. Publish status update and ETA.

### Metric Drift Runbook
1. Confirm metric engine version and rule version consistency.
2. Compare recent race outputs against deterministic benchmark race.
3. Check provider/model version or pricing snapshot changes.
4. Isolate affected metrics and revert to previous evaluator version if needed.

### Replay Missing Data Runbook
1. Identify missing trace segments by query run ID.
2. Check worker stage failure logs and retry history.
3. Recompute replay projection from raw trace if available.
4. Mark unrecoverable replays with explicit incomplete reason.

## Change Management
- Rule changes and metric engine updates require recorded change request.
- Production-like config changes must be reviewed and linked to rollback plan.
- Any change impacting comparability must update rule/version metadata.

## On-Call Requirements
1. Rotating owner for API/worker services.
2. Pager routing for SEV-1 and SEV-2 alerts.
3. Escalation matrix with provider support contacts.

## Auditability Requirements
- Every race and report generation action emits audit event.
- Audit event includes actor, action type, target entity, and timestamp.
- Immutable history for strategy version registrations and dataset version updates.

## Operational Hardening for M4
1. Synthetic race canary executed on schedule.
2. Alert fatigue reduction through threshold tuning.
3. Disaster recovery validation drills.
4. Capacity regression tracking based on race size tiers.

