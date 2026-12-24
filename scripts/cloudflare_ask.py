#!/usr/bin/env python3
"""Cloudflare Workers AI helper, free tier. Usage: cloudflare_ask.py '<prompt>' [model]"""
import json, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

ACCOUNT_ID = "6172f1524abf80a8b4d35278e422d3be"
DEFAULT_MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")

def ask(prompt, model=DEFAULT_MODEL):
    body = json.dumps({"messages": [{"role": "user", "content": prompt}],
                       "max_tokens": 2000}).encode()
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{model}",
        data=body, headers={"Content-Type": "application/json",
                            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"})
    add_surrogate_to_request(req, "custom.cloudflare", allowed_hosts=["api.cloudflare.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=90) as r:
            data = read_json_response(r)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}", file=sys.stderr); sys.exit(1)
    result = data.get("result", {})
    print(result.get("response") or json.dumps(result, ensure_ascii=False))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    ask(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else DEFAULT_MODEL)
