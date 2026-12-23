"""Loads the corpus, splits it into chunks and filters by service and version."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

CORPUS_DIR = Path(__file__).parent / "corpus"


@dataclass(frozen=True)
class Chunk:
    chunk_id: str      # e.g. "RB-002#fix", this is also the citation
    doc_id: str        # e.g. "RB-002"
    source: str        # "runbook", "postmortem" or "ownership"
    title: str
    section: str
    text: str
    service: str       # a service name, or "all"
    versions: str      # e.g. ">=2.4,<2.5", or "all"
    path: str


def parse_version(value: str) -> tuple[int, ...] | None:
    """'v2.4.1' -> (2, 4, 1). Returns None when it is not a version number."""
    match = re.fullmatch(r"v?(\d+(?:\.\d+){0,3})(?:[-+].*)?", str(value).strip())
    if not match:
        return None
    parts = [int(p) for p in match.group(1).split(".")]
    return tuple(parts + [0] * (4 - len(parts)))


def version_matches(version: tuple[int, ...], rule: str) -> bool:
    """True when the version satisfies every part of a rule such as '>=2.4,<2.5'."""
    if rule == "all":
        return True
    checks = {
        ">=": lambda a, b: a >= b,
        "<=": lambda a, b: a <= b,
        "==": lambda a, b: a == b,
        ">": lambda a, b: a > b,
        "<": lambda a, b: a < b,
    }
    for part in rule.split(","):
        match = re.fullmatch(r"(>=|<=|==|>|<)(.+)", part.strip())
        limit = parse_version(match.group(2)) if match else None
        if limit is None:
            raise ValueError(f"Bad version rule in the corpus: {rule!r}")
        if not checks[match.group(1)](version, limit):
            return False
    return True


def load_chunks(corpus_dir: Path = CORPUS_DIR) -> list[Chunk]:
    """One chunk per '## ' section of every runbook and postmortem."""
    chunks: list[Chunk] = []
    seen: set[str] = set()
    for folder, source in (("runbooks", "runbook"), ("postmortems", "postmortem")):
        for path in sorted((corpus_dir / folder).glob("*.md")):
            parts = path.read_text(encoding="utf-8").split("---\n", 2)
            if len(parts) != 3:
                raise ValueError(f"{path.name}: the header between --- lines is missing")
            meta, body = yaml.safe_load(parts[1]), parts[2]
            missing = {"id", "title", "service", "versions"} - set(meta)
            if missing:
                raise ValueError(f"{path.name}: missing metadata {sorted(missing)}")
            if meta["id"] in seen:
                raise ValueError(f"{path.name}: duplicate id {meta['id']}")
            seen.add(meta["id"])
            version_matches((0, 0, 0, 0), str(meta["versions"]))  # fail early on a bad rule
            for block in re.split(r"^## ", body, flags=re.M)[1:]:
                section, _, text = block.partition("\n")
                slug = re.sub(r"[^a-z0-9]+", "-", section.lower()).strip("-")
                chunks.append(Chunk(
                    chunk_id=f"{meta['id']}#{slug}", doc_id=meta["id"], source=source,
                    title=meta["title"], section=section.strip(), text=text.strip(),
                    service=meta["service"], versions=str(meta["versions"]),
                    path=path.relative_to(corpus_dir).as_posix(),
                ))
    return chunks


def load_ownership(corpus_dir: Path = CORPUS_DIR) -> dict[str, dict]:
    path = corpus_dir / "ownership.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))["services"] if path.exists() else {}


def filter_chunks(chunks: list[Chunk], sources: list[str], service: str | None,
                  version: tuple[int, ...] | None, version_unreadable: bool = False) -> list[Chunk]:
    """The hard filter. It runs before any search, so a wrong-version document can never be ranked."""
    kept = []
    for c in chunks:
        if c.source not in sources:
            continue
        if service and c.service not in (service, "all"):
            continue
        if version and not version_matches(version, c.versions):
            continue
        if version_unreadable and c.versions != "all":
            continue
        kept.append(c)
    return kept
