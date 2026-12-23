"""Try it: python -m rag "pods restart, OOMKilled" --service search-api --version 5.0.2"""
import argparse
import json

from . import retrieve

p = argparse.ArgumentParser(prog="python -m rag")
p.add_argument("query")
p.add_argument("--service")
p.add_argument("--version")
p.add_argument("--json", action="store_true", help="print the full result")
a = p.parse_args()
r = retrieve(a.query, a.service, a.version)
if a.json:
    print(json.dumps(r, indent=2))
else:
    print("WHAT THE AGENT DID")
    for step in r["trace"]:
        print("  " + step["step"] + ": " + ", ".join(f"{k}={v}" for k, v in step.items() if k != "step"))
    print(f"\nSTATUS {r['status']}   CONFIDENCE {r['confidence']}")
    for w in r["warnings"]:
        print("WARNING " + w)
    if r["message"]:
        print(r["message"])
    for c in r["chunks"]:
        print(f"\n[{c['id']}] {c['title']} / {c['section']} (versions: {c['versions']})\n{c['text']}")
