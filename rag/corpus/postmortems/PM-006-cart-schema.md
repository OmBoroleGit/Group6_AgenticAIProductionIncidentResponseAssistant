---
id: PM-006
title: cart-api failed on carts saved by an older version
service: cart-api
versions: ">=7.0"
---
## Summary
Some customers could not open their cart for 19 minutes in September 2026.
## Root cause
Release 7.1.0 changed the saved cart format and could not read carts written before it.
## Resolution
Rolled back to 7.0.5, approved by the on-call lead, then shipped a version that reads both formats.
## Lessons
New code must read data written by the previous version.
