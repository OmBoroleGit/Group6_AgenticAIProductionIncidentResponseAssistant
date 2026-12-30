"""A plain-English screen for the on-call engineer. Uses the same detective as run.py.
  python friendly.py incidents/inc01.json
"""
import json
import sys
import uuid

from langgraph.types import Command

import stubs as T
from graph import build_graph

PROGRESS = {
    "triage": "Worked out what kind of problem it is",
    "gather_evidence": "Collected the clues",
    "hypothesis": "Made a guess at the cause",
    "verify": "Checked the guess against the clues",
}

# cause -> (what it means, what a person should do if there is no automatic fix)
MEANING = {
    "bad deploy": ("The latest update probably broke it.", "Ask the developers to check the update."),
    "missing index": ("The database reads far too many rows to find a few.",
                      "Ask the database team to add the missing index."),
    "lock contention": ("The database is stuck waiting for another job to finish.",
                        "Ask the database team about the job holding the lock."),
    "N+1 queries": ("One page is asking the database for data far too many times.",
                    "Ask the developers to fetch the data in one request."),
    "disk full": ("The disk is full, so nothing new can be saved.", "Free up disk space."),
    "expired certificate": ("A security certificate has expired.", "Renew the certificate."),
    "memory leak / OOM": ("The service ran out of memory and keeps restarting.",
                          "Ask the developers to check memory use."),
    "config error": ("A setting is missing or wrong.", "Check the service's settings."),
}
READINGS = {"error_rate": ("Failed requests", "%"), "p99_ms": ("Slowest response time", " ms"),
            "memory_mb": ("Memory used", " MB"), "disk_used_pct": ("Disk used", "%"),
            "db_queries_per_req": ("Database requests per page", "")}

def show(text=""):
    print(T.check_output(text))  # everything shown passes the output safety check

def explain_clue(clue):
    source, text = clue["source"], clue["text"]
    if source == "deploys":
        d = json.loads(text)
        return f"Version {d['version']} went live at {d['time']}"
    if source == "metrics":
        parts = []
        for key, values in json.loads(text).items():
            name, unit = READINGS.get(key, (key, ""))
            parts.append(f"{name} went from {values[0]}{unit} to {values[-1]}{unit}")
        return "; ".join(parts)
    if source.startswith("a2a"):
        return f"Database specialist: {text}"
    if source.startswith("rag:"):
        return f"Matching guide: {source[4:].split('#')[0]}"
    return f"Log: {text}"

def show_diagnosis(state):
    guess = state["hypotheses"][-1]
    meaning, next_step = MEANING.get(guess["mechanism"], (guess["mechanism"], "Investigate further."))
    show("\nWHAT WENT WRONG")
    show(f"  {meaning}")
    show(f"  Details: {guess['detail']}")
    show("\nWHY I THINK SO")
    clues = {c["id"]: c for c in state["evidence"]}
    for line in dict.fromkeys(explain_clue(clues[i]) for i in state["citations"]):
        show(f"  - {line}")
    return next_step

def ask_human(fix, next_step):
    show("\nWHAT I SUGGEST")
    if fix["action"] == "none":
        show(f"  I can't fix this one for you. {next_step}")
        return {"approved": False, "approver_name": ""}
    if fix["action"] == "rollback":
        show(f"  Take {fix['service']} back to version {fix['to_version']}.")
    else:
        show(f"  {fix['action'].capitalize()} {fix['service']}. Then: {next_step}")
    name = input("\nType your name to approve, or press Enter to say no: ").strip()
    return {"approved": bool(name), "approver_name": name}

def show_result(fix, approval, result):
    show("\nRESULT")
    if fix["action"] == "none":
        show("  Nothing was changed.")
    elif not approval["approved"]:
        show("  You said no, so nothing was changed.")
    elif result.startswith(("[SIMULATED]", "[STUB]")):
        show(f"  Done (practice run, no real system was touched). Approved by {approval['approver_name']}.")
    else:
        show(f"  The fix did not go through: {result}")

def main(path):
    alert = T.load_incident(path)["alert"]
    show(f"\nALERT: {alert['service']} (version {alert['version']})\n  {alert['message']}\n")
    show("Investigating. This can take a minute or two...")

    app = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    for step in app.stream({"alert": alert}, config, stream_mode="updates"):
        for name in step:
            if name in PROGRESS:
                show(f"  [done] {PROGRESS[name]}")

    state = app.get_state(config).values
    if not state.get("verified"):
        show("\nI'M NOT SURE\n  I couldn't confirm the cause, so I won't guess. A person needs to look.")
        show("\nRESULT\n  Nothing was changed.")
        return
    next_step = show_diagnosis(state)
    approval = ask_human(state["proposed_fix"], next_step)
    final = app.invoke(Command(resume=approval), config)
    show_result(state["proposed_fix"], approval, final["execution_result"])

if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as error:
        print("\nI couldn't finish. Check that Ollama is open and start_servers.py is running.")
        print(f"Technical detail: {error}")
