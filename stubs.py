"""Stub tools with the AGREED signatures. Teammates replace these one by one:
  - retrieve()                         -> Person 2 (Agentic RAG)
  - get_logs/get_metrics/list_deploys  -> Person 3 (MCP read server)
  - rollback()                         -> Person 3 (MCP write server)
  - ask_db_agent()                     -> Person 3 (A2A DB specialist)
  - check_* guardrails                 -> Person 4
Keep the signatures identical so swapping is a one-line import change.
"""
import json
from pathlib import Path

_CURRENT = {}  # the incident being replayed; stubs read from it


def load_incident(path):
    global _CURRENT
    _CURRENT = json.loads(Path(path).read_text())
    return _CURRENT


# ---------- MCP read (Person 3) ----------
def get_logs(service, since=None):
    return _CURRENT.get("logs", [])


def get_metrics(service):
    return _CURRENT.get("metrics", {})


def list_deploys(service):
    return _CURRENT.get("deploys", [])


# ---------- MCP write (Person 3) ----------
def rollback(service, to_version, approver_name):
    return f"[STUB] rolled back {service} to {to_version} (approved by {approver_name})"


# ---------- RAG (Person 2) ----------
def retrieve(query, service, version):
    return {"chunks": [{"id": "RB-1", "text": f"Runbook for {service}: if errors start right "
                        f"after a deploy, roll back to the previous version."}],
            "citations": ["runbooks/" + service + ".md"], "confidence": 0.8}


# ---------- A2A DB agent (Person 3) ----------
def ask_db_agent(service, question):
    sq = _CURRENT.get("slow_queries", [])
    return {"findings": sq[0] if sq else "no slow queries found", "status": "completed"}


# ---------- Guardrails (Person 4) ----------
ALLOWED_ACTIONS = {"rollback", "restart", "scale_up", "none"}


def check_input(alert):
    return alert  # Person 4: sanitise + injection detection


def check_tool_call(action, approval):
    if action not in ALLOWED_ACTIONS:
        return False, f"action '{action}' not in allow-list"
    if action != "none" and not (approval.get("approved") and approval.get("approver_name")):
        return False, "no named approval"
    return True, "ok"


def check_output(text):
    return text  # Person 4: secret masking
