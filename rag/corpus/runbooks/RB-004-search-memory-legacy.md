---
id: RB-004
title: Out of memory restarts on search-api before 5.0
service: search-api
versions: "<5.0"
---
## Symptoms
- Pods restart with `OOMKilled` while large result pages are requested.
## Diagnose
1. Before 5.0 there is no result cache. Memory use follows the page size of the request.
2. Find requests with a page size above 500.
## Fix
1. Lower `MAX_PAGE_SIZE` to 200.
2. Propose the action `restart` for the pods that are still close to the memory limit.
## Verify
- Container memory stays below 70 percent of the limit for 30 minutes.
