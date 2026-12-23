---
id: PM-005
title: notification-svc filled its disk with debug logs
service: notification-svc
versions: ">=1.2"
---
## Summary
Notifications stopped for 27 minutes in August 2026 because writes failed.
## Root cause
Debug logging was left on after an investigation and filled the disk in two days.
## Resolution
Restarted the service, which rotated the logs, and turned debug logging off.
## Lessons
Alert when disk use passes 80 percent.
