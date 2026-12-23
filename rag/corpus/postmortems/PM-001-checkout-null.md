---
id: PM-001
title: checkout-api null pointer on guest payments
service: checkout-api
versions: ">=2.0"
---
## Summary
Guest payments failed with 5xx errors for 21 minutes in March 2026, after release 2.1.0.
## Root cause
A new code path read the saved card of a customer who had none, so it threw a `NullPointerException`.
## Resolution
Rolled back to 2.0.6, approved by the on-call lead.
## Lessons
The first exception came 40 seconds after the deploy. Always compare those two times first.
