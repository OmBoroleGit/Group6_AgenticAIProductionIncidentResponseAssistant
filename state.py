"""Shared state object - the agreed contract. Every node reads/writes this."""
from typing import TypedDict, Optional


class IncidentState(TypedDict, total=False):
    alert: dict                    # raw alert from the incident file
    service: str
    version: str
    incident_type: str             # deploy | db | config | unknown  (set by triage)
    evidence: list                 # [{"id": "E1", "source": "logs", "text": ...}]
    hypotheses: list               # every hypothesis tried, for the audit/postmortem
    verify_attempts: int
    verified: bool
    verify_feedback: str           # why verify rejected the last hypothesis (drives the retry)
    root_cause: Optional[str]
    citations: list                # evidence ids backing root_cause
    proposed_fix: Optional[dict]   # {"action": "rollback", "target": ...}
    approval: dict                 # {"approved": bool, "approver_name": str}
    execution_result: Optional[str]
    postmortem: Optional[str]
    audit_trail: list              # one entry per node step


MAX_VERIFY_LOOPS = 3
