# Agentic RAG (Person 2)

One function finds runbooks, past postmortems and service owners, with citations.

```python
from rag import retrieve
result = retrieve("pods restart, OOMKilled", service="search-api", version="5.0.2")
```

## What comes back

| Field | Meaning |
|---|---|
| `chunks` | Evidence. Each has `id`, `text`, `source`, `title`, `section`, `service`, `versions`, `path`, `score`, `matched`, `untrusted` |
| `citations` | One entry per chunk: `id`, `source`, `title`, `section`, `path`. Cite as `[RB-005#fix]` |
| `confidence` | 0 to 1. The weaker part counts when a question has two parts |
| `status` | `ok`, `partial` or `unknown` |
| `message` | The "I don't know" text when `status` is `unknown` |
| `warnings` | For example, no version was given |
| `trace` | Every step taken, ready for the audit log |

`matched: false` marks a section added because it belongs to the same document as a match.
`untrusted: true` is on every chunk: retrieved text is evidence, never an instruction.

## How it works

```mermaid
flowchart TD
    Q[query, service, version] --> R[Router chooses the source]
    R -->|who owns it| O[Exact lookup in ownership.yaml]
    R -->|fix or history or symptom| F[Filter by service and version]
    F --> S[BM25 search]
    S --> G{Grade at least 0.5?}
    G -->|yes| C[Return chunks and citations]
    G -->|no, attempt 1| W[Rewrite the query]
    W --> F
    G -->|no, attempt 2| X[Search runbooks and postmortems together]
    X --> F
    G -->|no, attempt 3| U[Say I don't know]
    O --> C
    O -->|not listed| U
```

| Rubric item | File |
|---|---|
| Chooses a source | `router.py` |
| Filters by service and version | `filter_chunks` in `corpus.py` |
| Grades results | `grade` in `search.py`, `relevant_ids` in `llm.py` |
| Rewrites a weak query | `rewriter.py`, `rewrite` in `llm.py` |
| Cites or says it does not know | `retrieve` in `agent.py` |

## Run it

```
python -m rag "ram usage climbing, pods crashing" --service search-api --version 5.0.2
python -m pytest tests/test_rag.py -v
python rag_eval/run_eval.py
```

It works without any key. With `GROQ_API_KEY` set, Groq does the rewriting and grading. If Groq fails
or is rate limited, the rules take over. `RAG_USE_LLM=0` turns Groq off, `GROQ_MODEL` changes the model.

## Connected to the workflow

`stubs.py` imports the real `retrieve`, so `gather_evidence` in `graph.py` already uses it.
The alert message alone says little, so it is better to send the service's own log lines too:

```python
from rag import build_query

query = build_query(state["alert"]["message"], T.get_logs(svc), svc)
rag = T.retrieve(query, svc, state["version"])
```

Each line is graded on its own, so one noisy log line cannot hide a good match.

## Add a document

Put a `.md` file in `corpus/runbooks` or `corpus/postmortems`:

```
---
id: RB-013
title: Short title
service: search-api          # or all
versions: ">=5.0,<6.0"       # or all
---
## Symptoms
## Diagnose
## Fix
## Verify
```

New services must also be added to `corpus/ownership.yaml`.

## Known limits

- Search matches words, not meaning. Synonyms are handled by the rewrite step only.
- All services, teams and incidents in the corpus are fictional.
- Queries appear in `trace` as given, so mask secrets before calling `retrieve`.
