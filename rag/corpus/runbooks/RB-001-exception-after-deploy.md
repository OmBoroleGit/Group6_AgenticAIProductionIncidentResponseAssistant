---
id: RB-001
title: Unhandled exceptions and 5xx errors after a deploy, rollback procedure
service: all
versions: "all"
---
## Symptoms
- 5xx error rate jumps within 15 minutes of a deploy.
- Logs repeat a new unhandled exception such as `NullPointerException`, `KeyError` or `TypeError`, always from the same function.
## Diagnose
1. Call `list_deploys` and compare the deploy time with the first exception.
2. Read the function named in the exception and check whether the deploy changed it.
3. Confirm that traffic and dependencies are normal, so the release is the only change.
## Fix
1. Propose the action `rollback` to the previous version.
2. Wait for approval by a named human. Never roll back without it.
## Verify
- The exception stops and the error rate returns to its earlier level within 10 minutes.
