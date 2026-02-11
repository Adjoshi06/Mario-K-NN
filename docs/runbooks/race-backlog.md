# Race Backlog Runbook

1. Check queue depth and running jobs.
2. Inspect provider timeout or DB write errors.
3. Increase worker concurrency if host capacity allows.
4. Pause new race submissions if backlog continues to grow.
5. Publish incident status with ETA.