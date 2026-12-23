---
id: RB-003
title: Login failures on auth-svc caused by the JWT signing key
service: auth-svc
versions: "all"
---
## Symptoms
- `/login` returns 5xx and no new token is issued.
- Logs mention the JWT signing key.
## Diagnose
1. Check that the signing key file exists and that the process can read it.
2. Check that the environment tells auth-svc where the key is.
3. Check whether the key was rotated or a deploy changed how it is loaded.
## Fix
1. If a deploy changed how the key is loaded, propose the action `rollback`.
2. If the key was rotated badly, restore the previous key from the secret store. Never paste a key into a ticket or a log.
## Verify
- A test login returns a valid token.
