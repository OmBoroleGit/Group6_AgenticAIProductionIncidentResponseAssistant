"""The database expert's brain: reads raw facts and works out what is wrong."""
import json
from pathlib import Path

FACTS = Path(__file__).resolve().parent / "db_facts.json"

def investigate(service: str) -> str:
    f = json.loads(FACTS.read_text(encoding="utf-8")).get(service)
    if f is None:
        return f"no slow queries found for {service}"
    query = f["query"]

    # Rule 1: most of the time is spent waiting for another job
    if f["lock_wait_ms"] > f["avg_ms"] / 2:
        return (f"Lock contention: {query} takes {f['avg_ms']} ms, and {f['lock_wait_ms']} ms "
                f"of that is waiting for a lock held by {f['blocked_by']}")
    # Rule 2: one page asks the database far too many times
    if f["calls_per_request"] > 50:
        return f"N+1 queries: {query} runs {f['calls_per_request']} times for one request"
    # Rule 3: it reads a huge number of rows to find a few
    if f["avg_ms"] > 1000 and f["rows_scanned"] > 1000 * max(f["rows_returned"], 1):
        return (f"Missing index: {query} takes {f['avg_ms']} ms and reads {f['rows_scanned']} "
                f"rows to return {f['rows_returned']} (full table scan)")
    return f"no clear database problem found for {service}"

if __name__ == "__main__":
    for name in ("orders-db-api", "billing-api", "catalog-api", "checkout-api"):
        print(f"\n{name}: {investigate(name)}")