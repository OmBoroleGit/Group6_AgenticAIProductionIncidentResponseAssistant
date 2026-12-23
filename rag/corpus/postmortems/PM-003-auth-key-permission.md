---
id: PM-003
title: auth-svc could not read its JWT signing key
service: auth-svc
versions: ">=3.0"
---
## Summary
Logins failed for 16 minutes in June 2026.
## Root cause
The signing key file had been restored with the wrong permissions, so auth-svc could not read it.
## Resolution
The file permissions were corrected and the service was restarted.
## Lessons
Check the file, its permissions and the setting that points to it, in that order.
