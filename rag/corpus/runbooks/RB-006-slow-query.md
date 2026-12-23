---
id: RB-006
title: High latency caused by slow database queries
service: all
versions: "all"
---
## Symptoms
- p99 latency is far above normal while CPU and memory are normal.
- Logs show requests that took more than 1000 ms, or slow query entries.
## Diagnose
1. Ask the database specialist agent for the slowest queries and their query plans.
2. A full table scan points to a missing index.
3. A query that is quick alone but slow in production may be waiting on a lock.
## Fix
1. Missing index: a database owner creates it without blocking writes. No automatic action, propose `none`.
2. If a deploy introduced the query, propose the action `rollback`.
## Verify
- The query plan uses an index and p99 latency is back to normal.
