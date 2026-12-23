"""Retrieval score: python rag_eval/run_eval.py"""
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.agent import AgenticRAG
from rag.llm import GroqLLM

llm = GroqLLM.from_env()
rag = AgenticRAG(llm=llm)
print("Mode:", f"Groq ({llm.model})" if llm else "rules only (no GROQ_API_KEY)")
data = yaml.safe_load((Path(__file__).parent / "questions.yaml").read_text(encoding="utf-8"))
for split, cases in data.items():
    right = 0
    start = time.time()
    for case in cases:
        r = rag.retrieve(case["q"], case["service"], str(case["version"]))
        got = r["chunks"][0]["doc_id"] if r["chunks"] else "unknown"
        ok = got in (case["expect"], case.get("also"))
        right += ok
        tries = sum(s["step"] == "search" for s in r["trace"])
        print(f"  {'PASS' if ok else 'FAIL'}  {case['q'][:58]:58}  got {got}, wanted {case['expect']} "
              f"(confidence {r['confidence']}, searches {tries})")
    print(f"{split}: {right}/{len(cases)} correct in {time.time() - start:.2f} s\n")
