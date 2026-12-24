#!/usr/bin/env python3
"""Cohere helper, trial key. Usage: cohere_ask.py '<prompt>' [model]"""
import json, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

DEFAULT_MODEL = "command-a-03-2025"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")

def ask(prompt, model=DEFAULT_MODEL):
    body = json.dumps({"model": model,
                       "messages": [{"role": "user", "content": prompt}],
                       "max_tokens": 2000}).encode()
    req = urllib.request.Request(
        "https://api.cohere.com/v2/chat", data=body,
        headers={"Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"})
    add_surrogate_to_request(req, "custom.cohere", allowed_hosts=["api.cohere.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=90) as r:
            data = read_json_response(r)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}", file=sys.stderr); sys.exit(1)
    parts = data.get("message", {}).get("content", [])
    print("".join(p.get("text", "") for p in parts))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    ask(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else DEFAULT_MODEL)
