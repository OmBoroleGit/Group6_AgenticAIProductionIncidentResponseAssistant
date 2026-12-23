"""Tiny client for a local Ollama model. No extra packages needed.
Change the model with:  export LLM_MODEL=llama3.1:8b
"""
import json
import os
import urllib.request

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
MODEL = os.getenv("LLM_MODEL", "qwen2.5:7b")


def chat_json(system: str, user: str, timeout: int = 90) -> dict:
    """Send one prompt, get back a parsed JSON object (Ollama's JSON mode)."""
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "format": "json",          # forces valid JSON output
        "stream": False,
        "options": {"temperature": 0},   # same input -> same answer, so eval is repeatable
    }).encode()
    req = urllib.request.Request(OLLAMA_URL, data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        content = json.loads(r.read())["message"]["content"]
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {}
