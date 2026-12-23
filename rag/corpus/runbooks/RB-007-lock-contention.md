---
id: RB-007
title: Query timeouts on billing-api caused by lock waits
service: billing-api
versions: "all"
---
## Symptoms
- Logs show `query timeout` and database timeouts, often at the same time each night.
- p99 latency rises although traffic is low.
## Diagnose
1. Ask the database specialist agent which session holds the locks and which queries wait.
2. Compare the start time with the scheduled jobs in cron.
3. An old deploy is unlikely to be the cause when the problem starts at a job's start time.
## Fix
1. No automatic action, propose `none`. A database owner decides whether to stop the job.
2. Later, make the job commit in small batches so that locks are short.
## Verify
- No sessions wait on locks and query timeouts stop.
