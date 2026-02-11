# Replay Missing Data Runbook

1. Identify missing trace segment by `query_run_id`.
2. Inspect worker retry history for failed stage.
3. Recompute replay projection if raw trace exists.
4. Mark replay incomplete with explicit reason if unrecoverable.