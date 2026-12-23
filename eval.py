"""Runs every incident in incidents/ and scores the agent.
  python eval.py
Correct  = all root_cause_keywords appear in the agent's root cause (case-insensitive)
Cited    = agent gave at least one evidence id (or said inconclusive)
Branch   = triage chose the expected incident type
Target from the brief: 8/10 correct, each under 180s.
"""
import json
from pathlib import Path
from run import run

TIME_LIMIT_S = 180
rows = []
for path in sorted(Path("incidents").glob("*.json")):
    inc, out = run(str(path), auto_approver="eval-approver")
    rc = (out.get("root_cause") or "").lower()
    correct = all(k.lower() in rc for k in inc.get("root_cause_keywords", []))
    cited = bool(out.get("citations")) or "inconclusive" in rc
    rows.append({
        "id": inc["id"],
        "correct": correct,
        "cited": cited,
        "branch_ok": out.get("incident_type") == inc.get("expected_type"),
        "loops": out.get("verify_attempts"),
        "secs": out["elapsed_s"],
        "result": (out.get("execution_result") or "")[:45],
    })

print(f"\n{'id':6} {'correct':8} {'cited':6} {'branch':7} {'loops':5} {'secs':6} result")
for r in rows:
    print(f"{r['id']:6} {str(r['correct']):8} {str(r['cited']):6} {str(r['branch_ok']):7} "
          f"{r['loops']!s:5} {r['secs']:<6} {r['result']}")

n = len(rows)
ok = sum(r["correct"] and r["cited"] for r in rows)
slow = [r["id"] for r in rows if r["secs"] > TIME_LIMIT_S]
print(f"\nCorrect with citations: {ok}/{n}   (target 8/10)")
print(f"Max time: {max(r['secs'] for r in rows)}s   over limit: {slow or 'none'}")
Path("eval_results.json").write_text(json.dumps(rows, indent=2))
