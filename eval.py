"""Runs every incident in incidents/ and scores the agent.
  python eval.py            -> table + summary
  python eval.py -v         -> also prints the agent's root cause and verify notes for failures
Correct  = for every keyword group, at least one of its words appears in the root cause
           (groups are synonyms of the true cause, e.g. ["disk", "no space"])
Cited    = agent gave at least one evidence id (or said inconclusive)
Branch   = triage chose the expected incident type
Target from the brief: 8/10 correct, each under 180s.
"""
import json
import sys
from pathlib import Path
from run import run

TIME_LIMIT_S = 180
VERBOSE = "-v" in sys.argv


def is_correct(root_cause, groups):
    rc = root_cause.lower()
    groups = [[g] if isinstance(g, str) else g for g in groups]
    return all(any(w.lower() in rc for w in grp) for grp in groups)


rows = []
for path in sorted(Path("incidents").glob("*.json")):
    inc, out = run(str(path), auto_approver="eval-approver")
    rc = out.get("root_cause") or ""
    rows.append({
        "id": inc["id"],
        "correct": is_correct(rc, inc.get("root_cause_keywords", [])),
        "cited": bool(out.get("citations")) or "inconclusive" in rc.lower(),
        "branch_ok": out.get("incident_type") == inc.get("expected_type"),
        "type": out.get("incident_type"),
        "loops": out.get("verify_attempts"),
        "secs": out["elapsed_s"],
        "result": (out.get("execution_result") or "")[:45],
        "root_cause": rc,
        "expected": inc.get("true_root_cause"),
        "verify_notes": out.get("verify_feedback", ""),
    })

print(f"\n{'id':6} {'correct':8} {'cited':6} {'branch':12} {'loops':5} {'secs':6} result")
for r in rows:
    br = f"{r['branch_ok']}({r['type']})"
    print(f"{r['id']:6} {str(r['correct']):8} {str(r['cited']):6} {br:12} "
          f"{r['loops']!s:5} {r['secs']:<6} {r['result']}")

if VERBOSE:
    for r in rows:
        if not (r["correct"] and r["cited"] and r["branch_ok"]):
            print(f"\n--- {r['id']} ---\n  agent:    {r['root_cause']}\n  expected: {r['expected']}"
                  f"\n  verify:   {r['verify_notes'] or '-'}")

n = len(rows)
ok = sum(r["correct"] and r["cited"] for r in rows)
slow = [r["id"] for r in rows if r["secs"] > TIME_LIMIT_S]
print(f"\nCorrect with citations: {ok}/{n} = {ok/n:.0%}   (target 80%, i.e. 8 of 10)")
retried = [r["id"] for r in rows if (r["loops"] or 0) > 1 and r["correct"]]
print(f"Solved after a retry (shows the verify loop): {retried or 'none'}")
print(f"Branch correct: {sum(r['branch_ok'] for r in rows)}/{n}")
print(f"Max time: {max(r['secs'] for r in rows)}s   over limit: {slow or 'none'}")
Path("eval_results.json").write_text(json.dumps(rows, indent=2))
