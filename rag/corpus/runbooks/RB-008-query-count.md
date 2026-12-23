---
id: RB-008
title: Too many database queries per request on catalog-api
service: catalog-api
versions: "all"
---
## Symptoms
- `db_queries_per_req` spikes, one request runs hundreds of queries.
- p99 latency rises on list pages such as `/products`.
## Diagnose
1. Count the queries for one request. The same query repeated with a different id means related rows are loaded one at a time.
2. Check whether a recent deploy changed the ORM or how related rows are loaded.
## Fix
1. If a deploy caused it, propose the action `rollback`.
2. Later, load the related rows in one query and add a query count test.
## Verify
- Queries per request are back below 10.
