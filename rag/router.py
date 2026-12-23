"""Chooses which source to search."""
from __future__ import annotations

import re

OWNERSHIP = re.compile(
    r"\b(who (owns|is on[- ]?call|maintains|do i (page|call|contact))|own(s|er|ers|ership)\b|on[- ]?call (contact|team|engineer|person)"
    r"|escalat\w+ (to|path|contact|channel)|which team|contact for|depends on|dependenc(y|ies) of)", re.I)
HISTORY = re.compile(
    r"\b(happened before|seen (this )?before|previous(ly)?|past|last time|history of|similar incidents?|postmortems?|root cause of)\b", re.I)
HOW_TO = re.compile(
    r"\b(how (do|to|can|should)|fix|steps?|runbook|mitigat\w+|resolve|restart|procedure|roll ?back)\b", re.I)


def route(query: str) -> tuple[list[str], str]:
    """Returns the chosen sources and the reason, which goes into the trace."""
    sources, reasons = [], []
    if OWNERSHIP.search(query):
        sources.append("ownership")
        reasons.append("asks who owns or depends on a service")
    if HOW_TO.search(query):
        sources.append("runbook")
        reasons.append("asks how to fix something")
    if HISTORY.search(query):
        sources.append("postmortem")
        reasons.append("asks about past incidents")
    if not sources:
        return ["runbook", "postmortem"], "describes a symptom, so check known fixes and past incidents"
    return sources, "; ".join(reasons)
