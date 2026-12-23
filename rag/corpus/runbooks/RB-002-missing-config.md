---
id: RB-002
title: Missing or renamed configuration after a deploy
service: all
versions: "all"
---
## Symptoms
- Requests fail straight after start-up with `not found`, `unset` or `missing` messages about an environment variable, key or file path.
- Every request on the affected path fails, not only some.
## Diagnose
1. Find the exact variable name in the log line.
2. Compare the configuration the new version reads with what the environment sets. Read the deploy note for renamed settings.
3. If the variable was never set anywhere, the release and the environment are out of step.
## Fix
1. Propose the action `rollback` to the previous version, which still reads the old setting.
2. Set the new variable in the environment before deploying again.
## Verify
- The message is gone from the logs and requests on the affected path succeed.
