---
id: RB-009
title: Disk full, writes fail with no space left on device
service: all
versions: "all"
---
## Symptoms
- Logs show `write failed: No space left on device`.
- `disk_used_pct` is above 95 and the service is unhealthy.
## Diagnose
1. Find which volume is full. Log files that are not rotated are the usual cause.
2. Check whether debug logging was turned on.
## Fix
1. Propose the action `restart`, which rotates the logs and releases deleted files that are still open.
2. Turn log rotation back on.
## Verify
- `disk_used_pct` is below 80 and writes succeed.
