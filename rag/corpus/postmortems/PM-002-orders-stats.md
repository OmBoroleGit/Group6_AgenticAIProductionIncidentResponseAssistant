---
id: PM-002
title: orders-db-api latency from outdated table statistics
service: orders-db-api
versions: ">=1.5"
---
## Summary
The `/orders` page had p99 latency above 4 s for 35 minutes in May 2026.
## Root cause
Table statistics were outdated after a bulk import, so the database chose a slow query plan although the index existed.
## Resolution
A database owner refreshed the statistics. No rollback was needed.
## Lessons
Read the query plan before deciding between a missing index and outdated statistics.
