# Security and Governance Specification

## Purpose
Define baseline security controls and governance policies to protect data integrity, execution trustworthiness, and reproducibility.

## Security Posture (v1)
- Internal deployment with authenticated users.
- Principle of least privilege for API and infrastructure access.
- Security controls focused on dataset integrity, race correctness, and secrets protection.

## Threat Model
| Threat | Impact | Mitigation |
| --- | --- | --- |
| Unauthorized race execution | Resource abuse, noisy data | Role-based access control and API auth |
| Strategy tampering after race start | Invalid comparisons | Immutable strategy snapshots and hash checks |
| Dataset mutation mid-race | Reproducibility break | Dataset version immutability and content hash enforcement |
| Secret leakage in logs | Credential compromise | Secret redaction and restricted log fields |
| Replay exposure of sensitive content | Data disclosure | Dataset classification and redaction policies |

## Authentication and Authorization
- Bearer-token authentication required for all non-health endpoints.
- Role-based authorization:
  - `viewer`: read races, leaderboard, replay.
  - `operator`: create/cancel races, generate reports.
  - `admin`: register datasets/strategies, change rule versions.
- Authorization failures must be logged with actor context.

## Secrets Management
1. Provider API keys stored outside source repository.
2. Secrets injected at runtime via environment or secret manager.
3. No secrets allowed in strategy or dataset documents.
4. Log pipeline redacts known sensitive fields.

## Data Governance
### Dataset Classification
- Each dataset version must declare classification level:
  - `public`
  - `internal`
  - `restricted`

### Access Policy
- Restricted datasets require explicit role and environment allowlist.
- Replay views for restricted datasets may require citation text masking by policy.

## Reproducibility Governance
1. Every race stores immutable references:
  - dataset version and hash;
  - split manifest hash;
  - strategy version IDs and config hashes;
  - metric engine and rule versions;
  - provider pricing snapshot version.
2. Any rerun that changes one or more references must be marked as non-comparable unless explicitly approved.

## Integrity Controls
- Hash verification for dataset and strategy payloads at ingestion.
- Referential integrity across race, query runs, metrics, and cup results.
- Audit trail for all mutating operations.

## Audit Policy
| Event Type | Required Fields |
| --- | --- |
| Strategy registration | actor, strategy ID, version, config hash, timestamp |
| Dataset registration | actor, dataset version ID, content hash, timestamp |
| Race creation | actor, race ID, referenced versions, seed, timestamp |
| Rule update | actor, old/new rule version, reason, timestamp |
| Report generation | actor, race ID, artifact ID, timestamp |

## Compliance-Oriented Practices (Internal)
- Data retention and deletion schedule documented and enforced.
- Access logs retained for forensic analysis.
- Incident handling process records scope, impact, and remediation.

## Security Testing Requirements
1. Auth/authz endpoint access tests.
2. Input validation tests for strategy and dataset ingestion.
3. Secret redaction checks in API and worker logs.
4. Replay access checks for restricted dataset scenarios.

## Governance Decision Records
- Maintain architecture and policy decision records for:
  - metric changes;
  - cup rule changes;
  - dataset schema changes;
  - compatibility policy changes.
- Records must capture rationale, alternatives considered, and rollout impact.

## Known v1 Limitations
- No full external multi-tenant identity management.
- No advanced fine-grained row-level security policy in initial release.
- External compliance certifications out of scope for v1.

