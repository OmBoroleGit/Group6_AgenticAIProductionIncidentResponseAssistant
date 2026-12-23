"""Person 1: the agent workflow.
triage -> gather_evidence -> hypothesis -> verify (<=3 loops) -> [branch] propose_fix
       -> approval (human) -> execute -> postmortem
Hypothesis/verify are rule-based placeholders. Swap in LLM calls once the flow works.
"""
from datetime import datetime, timezone
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt

import stubs as T
from state import IncidentState, MAX_VERIFY_LOOPS


def _audit(state, node, detail):
    return state.get("audit_trail", []) + [{
        "ts": datetime.now(timezone.utc).isoformat(), "node": node, "detail": detail}]


# ---------------- nodes ----------------
def triage(state):
    alert = T.check_input(state["alert"])
    text = alert.get("message", "").lower()
    if "latency" in text or "query" in text or "db" in text:
        itype = "db"
    elif "error rate" in text or "5xx" in text:
        itype = "deploy"
    else:
        itype = "unknown"
    return {"service": alert["service"], "version": alert.get("version", ""),
            "incident_type": itype, "verify_attempts": 0, "evidence": [], "hypotheses": [],
            "audit_trail": _audit(state, "triage", itype)}


def gather_evidence(state):
    svc, ev = state["service"], list(state.get("evidence", []))
    n = len(ev)
    for line in T.get_logs(svc):
        n += 1; ev.append({"id": f"E{n}", "source": "logs", "text": line})
    for d in T.list_deploys(svc):
        n += 1; ev.append({"id": f"E{n}", "source": "deploys", "text": d})
    rag = T.retrieve(state["alert"]["message"], svc, state["version"])
    for c in rag["chunks"]:
        n += 1; ev.append({"id": f"E{n}", "source": f"rag:{c['id']}", "text": c["text"]})
    if state["incident_type"] == "db":          # BRANCH into A2A specialist
        db = T.ask_db_agent(svc, "Investigate slow queries")
        n += 1; ev.append({"id": f"E{n}", "source": "a2a:db_agent", "text": db["findings"]})
    return {"evidence": ev, "audit_trail": _audit(state, "gather_evidence", f"{len(ev)} items")}


def hypothesis(state):
    # TODO: replace with LLM call: "Given evidence (with ids), state root cause + cite ids"
    ev = state["evidence"]
    deploy = next((e for e in ev if e["source"] == "deploys"), None)
    db = next((e for e in ev if e["source"] == "a2a:db_agent"), None)
    if state["incident_type"] == "db" and db:
        h = {"cause": f"Slow query: {db['text']}", "cites": [db["id"]], "fix": "none"}
    elif deploy:
        h = {"cause": f"Bad deploy: {deploy['text']}", "cites": [deploy["id"]], "fix": "rollback"}
    else:
        h = {"cause": "unknown", "cites": [], "fix": "none"}
    return {"hypotheses": state["hypotheses"] + [h],
            "audit_trail": _audit(state, "hypothesis", h["cause"])}


def verify(state):
    # TODO: real check, e.g. error spike timestamp is after deploy timestamp
    h = state["hypotheses"][-1]
    ok = h["cause"] != "unknown" and len(h["cites"]) > 0
    out = {"verify_attempts": state["verify_attempts"] + 1, "verified": ok,
           "audit_trail": _audit(state, "verify", f"attempt {state['verify_attempts']+1}: {ok}")}
    if ok:
        out.update(root_cause=h["cause"], citations=h["cites"])
    return out


def route_after_verify(state):            # BOUNDED LOOP
    if state["verified"]:
        return "propose_fix"
    if state["verify_attempts"] >= MAX_VERIFY_LOOPS:
        return "inconclusive"
    return "gather_evidence"


def inconclusive(state):
    return {"root_cause": "Inconclusive after 3 attempts - needs human investigation",
            "proposed_fix": {"action": "none"},
            "audit_trail": _audit(state, "inconclusive", "loop limit hit")}


def propose_fix(state):
    h = state["hypotheses"][-1]
    fix = {"action": h["fix"], "service": state["service"]}
    if h["fix"] == "rollback":
        deploys = T.list_deploys(state["service"])
        fix["to_version"] = deploys[-1].get("previous_version") if deploys and isinstance(deploys[-1], dict) else "previous"
    return {"proposed_fix": fix, "audit_trail": _audit(state, "propose_fix", str(fix))}


def approval(state):                      # HUMAN APPROVAL STEP
    decision = interrupt({"root_cause": state["root_cause"], "citations": state["citations"],
                          "proposed_fix": state["proposed_fix"]})
    return {"approval": decision, "audit_trail": _audit(state, "approval", str(decision))}


def execute(state):
    fix, appr = state["proposed_fix"], state.get("approval", {})
    allowed, why = T.check_tool_call(fix["action"], appr)
    if not allowed:
        result = f"BLOCKED: {why}"
    elif fix["action"] == "rollback":
        result = T.rollback(fix["service"], fix.get("to_version"), appr["approver_name"])
    else:
        result = "no action executed"
    return {"execution_result": result, "audit_trail": _audit(state, "execute", result)}


def postmortem(state):
    cites = ", ".join(state.get("citations", [])) or "none"
    pm = (f"POSTMORTEM - {state['service']}\nRoot cause: {state['root_cause']}\n"
          f"Evidence: {cites}\nFix: {state.get('proposed_fix')}\n"
          f"Approval: {state.get('approval')}\nResult: {state.get('execution_result')}\n"
          f"Verify attempts: {state.get('verify_attempts')}")
    return {"postmortem": T.check_output(pm), "audit_trail": _audit(state, "postmortem", "drafted")}


# ---------------- wiring ----------------
def build_graph():
    g = StateGraph(IncidentState)
    for name, fn in [("triage", triage), ("gather_evidence", gather_evidence),
                     ("hypothesis", hypothesis), ("verify", verify),
                     ("inconclusive", inconclusive), ("propose_fix", propose_fix),
                     ("approval", approval), ("execute", execute), ("postmortem", postmortem)]:
        g.add_node(name, fn)
    g.set_entry_point("triage")
    g.add_edge("triage", "gather_evidence")
    g.add_edge("gather_evidence", "hypothesis")
    g.add_edge("hypothesis", "verify")
    g.add_conditional_edges("verify", route_after_verify,
                            ["propose_fix", "gather_evidence", "inconclusive"])
    g.add_edge("propose_fix", "approval")
    g.add_edge("inconclusive", "postmortem")
    g.add_edge("approval", "execute")
    g.add_edge("execute", "postmortem")
    g.add_edge("postmortem", END)
    return g.compile(checkpointer=MemorySaver())
