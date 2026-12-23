---
id: RB-012
title: Intermittent upstream timeouts
service: all
versions: "all"
---
## Symptoms
- A small, steady share of requests fails with `upstream timeout` at random times.
- The service's own CPU, memory and database are normal.
## Diagnose
1. Find which upstream the failing calls share. Look up its owner.
2. Check for network maintenance and for open incidents of that upstream.
3. A deploy from several days ago is weak evidence. If nothing lines up in time, report the cause as inconclusive.
## Fix
1. No automatic action, propose `none`. Hand over to a human with the evidence.
## Verify
- The error rate returns to normal without a change to this service.
