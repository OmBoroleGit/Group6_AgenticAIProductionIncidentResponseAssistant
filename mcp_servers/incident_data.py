"""Finds an incident by service name. Only my servers use this file."""
import json
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "incidents"

def find_incident(service: str) -> dict | None:
    for path in sorted(FOLDER.glob("*.json")):
        incident = json.loads(path.read_text(encoding="utf-8"))
        if incident["alert"]["service"] == service:
            return incident
    return None
