"""Run one incident end to end.
  python run.py incidents/inc01.json              -> asks you for approval
  python run.py incidents/inc01.json --auto Dolsy -> auto-approves as that name (for eval)
"""
import sys, time, uuid
from langgraph.types import Command
import stubs
from graph import build_graph


def run(path, auto_approver=None):
    inc = stubs.load_incident(path)
    app = build_graph()
    cfg = {"configurable": {"thread_id": str(uuid.uuid4())}}
    t0 = time.time()
    out = app.invoke({"alert": inc["alert"]}, cfg)
    if "__interrupt__" in out:                       # paused at human approval
        ask = out["__interrupt__"][0].value
        print("\n=== APPROVAL NEEDED ===")
        print("Root cause:", ask["root_cause"], "| cites:", ask["citations"])
        print("Proposed fix:", ask["proposed_fix"])
        if auto_approver:
            decision = {"approved": True, "approver_name": auto_approver}
        else:
            name = input("Type your name to approve (blank = reject): ").strip()
            decision = {"approved": bool(name), "approver_name": name}
        out = app.invoke(Command(resume=decision), cfg)
    out["elapsed_s"] = round(time.time() - t0, 2)
    return inc, out


if __name__ == "__main__":
    auto = sys.argv[3] if len(sys.argv) > 3 and sys.argv[2] == "--auto" else None
    inc, out = run(sys.argv[1], auto)
    print("\n" + out["postmortem"])
    print(f"\nExpected: {inc['true_root_cause']}   |   took {out['elapsed_s']}s")
