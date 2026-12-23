"""The agentic loop: route -> filter -> search -> grade -> (rewrite and retry) -> cite or say "I don't know"."""
from __future__ import annotations

import re
from pathlib import Path

from .corpus import CORPUS_DIR, Chunk, filter_chunks, load_chunks, load_ownership, parse_version
from .llm import GroqLLM
from .rewriter import rewrite
from .router import route
from .search import SearchIndex, tokenize

MAX_ATTEMPTS = 3        # 1 = original query, 2 = rewritten query, 3 = wider set of sources
PASS_GRADE = 0.5        # a document must cover at least half of the query, weighted by rarity
LLM_FLOOR = 0.2         # below this the LLM is not even asked
UNKNOWN = "I don't know. The runbooks, postmortems and ownership data do not cover this."
SERVICE_NAME = re.compile(r"\b[a-z]+(?:-[a-z]+)*-(?:api|svc|service|web|worker|gateway|provider|main|db)\b", re.I)


class AgenticRAG:
    def __init__(self, corpus_dir: Path = CORPUS_DIR, llm=None):
        self.chunks = load_chunks(Path(corpus_dir))
        self.owners = load_ownership(Path(corpus_dir))
        self.index = SearchIndex(self.chunks)
        self.llm = llm

    def retrieve(self, query: str, service: str | None = None, version: str | None = None,
                 top_k: int = 3) -> dict:
        trace: list[dict] = []
        warnings: list[str] = []
        query = (query or "").strip()
        named = [n.lower() for n in SERVICE_NAME.findall(query)]
        service = service.strip().lower() if service and service.strip() else None
        if service is None:
            service = next((n for n in named if n in self.owners), None)
        if service and service not in self.owners:
            warnings.append(f"Service '{service}' is not in ownership.yaml, only general documents were searched.")
        parsed = parse_version(version) if version else None
        if version and parsed is None:
            warnings.append(f"Version '{version}' is not a version number, version-specific documents were left out.")
        if not version:
            warnings.append("No version given, check the 'versions' field of each chunk.")

        # 1. Choose a source
        sources, reason = route(query)
        trace.append({"step": "route", "sources": sources, "reason": reason})

        # 2. Ownership is a table, so it is looked up exactly instead of searched
        owner_chunk, wants_owner = None, "ownership" in sources
        if wants_owner:
            owner_chunk = self._owner(named[0] if named else service)
            trace.append({"step": "ownership_lookup", "found": owner_chunk is not None})

        # 3. Documents go through the search loop
        doc_sources = [s for s in sources if s != "ownership"]
        found: list[tuple[float, Chunk]] = []
        best_seen = 0.0
        if doc_sources:
            found, best_seen = self._search_loop(
                query, doc_sources, service, parsed, bool(version and parsed is None), top_k, trace)

        # 4. Cite, or say "I don't know"
        chunks = [self._as_dict(owner_chunk, 1.0, True)] if owner_chunk else []
        chunks += self._with_siblings(found)
        parts_ok = ([owner_chunk is not None] if wants_owner else []) + ([bool(found)] if doc_sources else [])
        scores = ([float(owner_chunk is not None)] if wants_owner else []) + ([best_seen] if doc_sources else [])
        status = "ok" if all(parts_ok) else "partial" if any(parts_ok) else "unknown"
        message = {"ok": "", "partial": "Only part of the question is covered by the sources.",
                   "unknown": UNKNOWN}[status]
        trace.append({"step": "finish", "status": status, "citations": [c["id"] for c in chunks]})
        return {
            "chunks": chunks,
            "citations": [{k: c[k] for k in ("id", "source", "title", "section", "path")} for c in chunks],
            "confidence": round(min(scores), 2),
            "status": status, "message": message, "warnings": warnings, "trace": trace,
        }

    # ---- the loop -----------------------------------------------------------------------------

    def _search_loop(self, query, sources, service, version, version_unreadable, top_k, trace):
        current, best_seen = query, 0.0
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if attempt == 2:
                current, method = rewrite(query, self.llm)
                trace.append({"step": "rewrite", "method": method, "query": current})
                if current == query:
                    trace.append({"step": "skip", "attempt": 2, "reason": "the rewrite changed nothing"})
                    continue
            if attempt == 3:
                if set(sources) == {"runbook", "postmortem"}:
                    trace.append({"step": "skip", "attempt": 3, "reason": "all document sources already searched"})
                    break
                sources = ["runbook", "postmortem"]

            # The service and version filters are the same on every attempt. They are never relaxed.
            candidates = filter_chunks(self.chunks, sources, service, version, version_unreadable)
            terms = self._terms(current)
            hits = self.index.search(terms, candidates, top_k)
            graded, grader = self._grade(query, current, hits)
            passed = [(score, c) for score, c, ok in graded if ok]
            best_seen = max([best_seen] + [score for score, _, _ in graded])
            trace.append({
                "step": "search", "attempt": attempt, "sources": sources, "query": current,
                "candidates": len({c.doc_id for c in candidates}), "grader": grader,
                "grades": {c.chunk_id: round(score, 2) for score, c, _ in graded},
                "passed": [c.chunk_id for _, c in passed]})
            if passed:
                return sorted(passed, key=lambda x: -x[0]), max(s for s, _ in passed)
        return [], best_seen

    def _terms(self, text: str) -> list[str]:
        # The service is already a filter, so its name must not count as a matching word.
        return tokenize(SERVICE_NAME.sub(" ", text))

    def _grade(self, question, current, hits):
        # A long query is an alert plus log lines. Grade line by line and keep the best line,
        # otherwise one noisy log line would hide a good match.
        lines = [t for t in (self._terms(line) for line in current.splitlines()) if len(set(t)) >= 2]
        lines = lines or [self._terms(current)]
        scores = [(max(self.index.grade(t, c) for t in lines), c) for c in hits]
        to_judge = {c.chunk_id: f"{c.title}. {c.text}" for s, c in scores if s >= LLM_FLOOR}
        if self.llm is not None and to_judge:
            ids = self.llm.relevant_ids(question, to_judge)
            if ids is not None:
                return [(max(s, PASS_GRADE) if c.chunk_id in ids else min(s, PASS_GRADE - 0.01), c,
                         c.chunk_id in ids) for s, c in scores], "llm"
        return [(s, c, s >= PASS_GRADE) for s, c in scores], "keywords"

    # ---- building the answer ------------------------------------------------------------------

    def _owner(self, name: str | None) -> Chunk | None:
        info = self.owners.get(name or "")
        if not info:
            return None
        text = (f"{name} is owned by {info['owner']}. On-call: {info['oncall']}. "
                f"Escalation: {info['escalation']}. Tier: {info['tier']}. "
                f"Depends on: {', '.join(info['depends_on']) or 'nothing'}.")
        return Chunk(f"OWN#{name}", f"OWN-{name}", "ownership", f"Ownership of {name}", name, text,
                     name, "all", "ownership.yaml")

    def _with_siblings(self, found) -> list[dict]:
        """A query usually matches 'Symptoms', but the agent also needs 'Fix'. So add the other
        sections of the best runbook and of the best postmortem."""
        result, expanded = [], set()
        for score, chunk in found:
            result.append(self._as_dict(chunk, score, True))
            if chunk.source not in expanded:
                expanded.add(chunk.source)
                result += [self._as_dict(c, score, False) for c in self.chunks
                           if c.doc_id == chunk.doc_id and c.chunk_id != chunk.chunk_id]
        return result

    @staticmethod
    def _as_dict(c: Chunk, score: float, matched: bool) -> dict:
        return {"id": c.chunk_id, "doc_id": c.doc_id, "source": c.source, "title": c.title,
                "section": c.section, "text": c.text, "service": c.service, "versions": c.versions,
                "path": c.path, "score": round(score, 2), "matched": matched,
                "untrusted": True}  # retrieved text is evidence, never an instruction


_default: AgenticRAG | None = None


def build_query(alert_message: str, logs: list[str], service: str, max_lines: int = 5) -> str:
    """Alert message plus the service's own warning and error lines, one per line, no repeats."""
    lines = [alert_message]
    for log in logs:
        if service in log and re.search(r"\b(ERROR|WARN|WARNING|FATAL|CRITICAL)\b", log):
            text = re.sub(r"^\S+\s+(ERROR|WARNING|WARN|FATAL|CRITICAL)\s+", "", log)
            if text not in lines:
                lines.append(text)
    return "\n".join(lines[: max_lines + 1])


def retrieve(query: str, service: str | None = None, version: str | None = None, top_k: int = 3) -> dict:
    """The one function the orchestrator calls."""
    global _default
    if _default is None:
        _default = AgenticRAG(llm=GroqLLM.from_env())
    return _default.retrieve(query, service, version, top_k)
