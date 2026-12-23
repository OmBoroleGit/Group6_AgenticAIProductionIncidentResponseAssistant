---
id: PM-004
title: billing-api database timeouts during month end
service: billing-api
versions: ">=4.0"
---
## Summary
billing-api returned query timeouts for 44 minutes at the end of July 2026.
## Root cause
A month-end report opened one long transaction, and other queries waited for it.
## Resolution
A database owner stopped the report and moved it to a read replica.
## Lessons
Look at what else runs against the database before blaming the application.
