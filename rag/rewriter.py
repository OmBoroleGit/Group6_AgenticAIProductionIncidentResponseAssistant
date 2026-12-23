"""Rewrites a weak query. Uses the LLM when there is one, otherwise a word list."""
from __future__ import annotations

import re

# What engineers say -> what the corpus says. Extend this list when a query fails.
SYNONYMS = {
    r"\boom\b|ram usage|heap usage": "out of memory",
    r"\blaggy\b|\bsluggish\b|\bcrawling\b|takes forever|taking forever": "slow latency",
    r"\bssl\b|\bcerts?\b": "TLS certificate",
    r"\blog ?ins?\b|\bsign[- ]?ins?\b|can'?t log in": "login",
    r"\bdb\b|\bpostgres\b|\bmysql\b|\bsql\b": "database",
    r"\bconns?\b": "connection",
    r"\bran out of\b|\bused up\b|\bmaxed out\b|\bno free\b": "exhausted",
    r"\bstuck\b|\bpil(ing|ed) up\b": "backlog",
    r"\brelease\b|\brollout\b|\bpushed\b|\bshipped\b": "deploy",
    r"\bcrash(es|ing|ed)?\b|\bdying\b|\bkeeps? dying\b": "restart",
    r"\bstorage\b|\bfilesystem\b": "disk",
    r"\bmails?\b": "email",
    r"\bthird[- ]party\b|\bdownstream\b": "upstream dependency",
    r"\brevert\b|\bundo\b": "rollback",
}


def rewrite_with_rules(query: str) -> str:
    for pattern, replacement in SYNONYMS.items():
        query = re.sub(pattern, replacement, query, flags=re.I)
    return query


def rewrite(query: str, llm=None) -> tuple[str, str]:
    """Returns the new query and how it was made ('llm' or 'rules')."""
    if llm is not None:
        text = llm.rewrite(query)
        if text:
            return text, "llm"
    return rewrite_with_rules(query), "rules"
