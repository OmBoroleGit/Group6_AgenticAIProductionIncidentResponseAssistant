---
id: RB-005
title: Out of memory restarts on search-api 5.0 and later
service: search-api
versions: ">=5.0"
---
## Symptoms
- 5xx errors rise while pods restart, logs show `OOMKilled` and container memory exceeded.
- `memory_mb` climbs steadily until it reaches the limit.
## Diagnose
1. Plot memory per container. A steady climb is a leak or a structure that grows without a limit, a sudden jump is one large request.
2. Check whether the climb began with a deploy, and read its note for new caches or buffers.
## Fix
1. If the climb began with a deploy, propose the action `rollback`.
2. If there was no deploy, propose the action `restart` to restore service, then take a heap dump.
## Verify
- Memory stays flat for 30 minutes and there are no new restarts.
