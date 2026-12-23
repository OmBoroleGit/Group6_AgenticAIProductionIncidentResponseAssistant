---
id: RB-011
title: TLS certificate problems on partner-gateway 6.0 and later
service: partner-gateway
versions: ">=6.0"
---
## Symptoms
- All outbound partner calls fail at once with `SSL handshake failed`.
- The failures begin at an exact time and there was no deploy.
## Diagnose
1. Read the `notAfter` date in the log line or on the certificate. If it has passed, the certificate has expired.
2. From 6.0 a renewal job replaces certificates. Check why it did not run.
## Fix
1. No automatic action, propose `none`. The security team runs the renewal job by hand.
2. A rollback does not help, because the certificate is not part of the release.
## Verify
- A test call to one partner completes the handshake and the new expiry date is at least 60 days away.
