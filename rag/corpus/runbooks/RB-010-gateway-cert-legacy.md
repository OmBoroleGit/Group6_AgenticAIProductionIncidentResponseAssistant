---
id: RB-010
title: TLS certificate problems on partner-gateway before 6.0
service: partner-gateway
versions: "<6.0"
---
## Symptoms
- Outbound partner calls fail with `SSL handshake failed`.
## Diagnose
1. Read the `notAfter` date of the certificate file on the host. Before 6.0 certificates are copied by hand.
## Fix
1. The security team copies a new certificate file to the host. No automatic action, propose `none`.
## Verify
- A test call to one partner completes the handshake.
