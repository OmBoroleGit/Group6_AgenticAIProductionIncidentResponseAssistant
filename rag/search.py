"""Text clean-up, BM25 ranking and the keyword grade."""
from __future__ import annotations

import math
import re
from collections import Counter

from .corpus import Chunk

STOPWORDS = set("""a an and are as at be been but by can could did do does for from had has have
how i if in into is it its me my not of on or our please should so than that the their then there these they
this to up us was we were what when where which who why will with would you your after before
error errors service services past previous previously similar incident incidents alert issue problem happening get getting info warn critical""".split())


def _stem(word: str) -> str:
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3 and not word.endswith("ss"):
            return word[: -len(suffix)]
    return word[:-1] if word.endswith("e") and len(word) > 4 else word


def tokenize(text: str) -> list[str]:
    """Lower-case stems. Splits snake_case and CamelCase, drops timestamps and long ids."""
    text = re.sub(r"\d{4}-\d\d-\d\d[T ]?[\d:.]*Z?|\b[0-9a-f]{8,}\b|\b\d+\.\d+[\d.]*\b", " ", text)
    text = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", text)
    words = re.findall(r"[a-z]+|\d+", text.lower())
    return [_stem(w) for w in words
            if w not in STOPWORDS and len(w) > 1 and (not w.isdigit() or len(w) == 3)]


class SearchIndex:
    """BM25 over sections. The grade looks at the whole document a section belongs to."""

    def __init__(self, chunks: list[Chunk]):
        self.tokens = {c.chunk_id: Counter(tokenize(f"{c.title} {c.section} {c.text}")) for c in chunks}
        self.doc_terms: dict[str, set[str]] = {}
        for c in chunks:
            self.doc_terms.setdefault(c.doc_id, set()).update(self.tokens[c.chunk_id])
        self.avg_len = sum(sum(t.values()) for t in self.tokens.values()) / max(len(self.tokens), 1)
        # idf: a rare word such as "certificate" counts more than a common one such as "deploy".
        n_docs = len(self.doc_terms)
        counts = Counter(t for terms in self.doc_terms.values() for t in terms)
        self.idf = {t: math.log(1 + (n_docs - n + 0.5) / (n + 0.5)) for t, n in counts.items()}
        self.unknown_idf = math.log(1 + (n_docs + 0.5) / 0.5)

    def bm25(self, terms: list[str], chunk: Chunk, k1: float = 1.5, b: float = 0.75) -> float:
        counts = self.tokens[chunk.chunk_id]
        length = sum(counts.values())
        score = 0.0
        for t in set(terms):
            tf = counts.get(t, 0)
            if tf:
                score += self.idf[t] * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / self.avg_len))
        return score

    def search(self, terms: list[str], candidates: list[Chunk], top_k: int) -> list[Chunk]:
        """Best section of each document, best document first."""
        ranked = sorted(((self.bm25(terms, c), c) for c in candidates), key=lambda x: (-x[0], x[1].chunk_id))
        best: dict[str, Chunk] = {}
        for score, c in ranked:
            if score > 0:
                best.setdefault(c.doc_id, c)
        return list(best.values())[:top_k]

    def grade(self, terms: list[str], chunk: Chunk) -> float:
        """0 to 1: the share of the query, weighted by word rarity, that the document covers."""
        wanted = set(terms)
        total = sum(self.idf.get(t, self.unknown_idf) for t in wanted)
        found = sum(self.idf[t] for t in wanted if t in self.doc_terms[chunk.doc_id])
        return found / total if total else 0.0
