import json, sys, time, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

PRIMARY = "gemini-flash-latest"
FALLBACK = "gemini-flash-lite-latest"
TIMEOUT = 60
MAX_CALLS = 3
MAX_TOTAL_TOKENS = 8000
MAX_OUTPUT_TOKENS = 2000
STOP_CODES = {401, 403, 429}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")

def call_once(prompt, model, mock=None, max_tokens=None, system=None):
    """Returns dict: status, text, finish_reason, in_tokens, out_tokens, elapsed, error"""
    start = time.time()
    if mock:
        time.sleep(0.05)
        if mock == "timeout":
            raise TimeoutError("mock timeout")
        if mock.startswith("http"):
            code = int(mock[4:])
            return {"status": code, "text": "", "finish_reason": None,
                    "in_tokens": 0, "out_tokens": 0,
                    "elapsed": round(time.time()-start, 2), "error": f"HTTP {code} (mock)"}
        if mock == "truncated":
            return {"status": 200, "text": "第一段完整。第二段被截", "finish_reason": "MAX_TOKENS",
                    "in_tokens": 10, "out_tokens": 2000,
                    "elapsed": round(time.time()-start, 2), "error": None}
        return {"status": 200, "text": "模擬回傳完整。", "finish_reason": "STOP",
                "in_tokens": 10, "out_tokens": 20,
                "elapsed": round(time.time()-start, 2), "error": None}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps({
        **({"systemInstruction": {"parts": [{"text": system}]}} if system else {}),
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": max_tokens or MAX_OUTPUT_TOKENS},
    }).encode()
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    add_surrogate_to_request(request, "custom.gemini", allowed_hosts=["generativelanguage.googleapis.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=TIMEOUT) as response:
            data = read_json_response(response)
            status = response.status
    except urllib.error.HTTPError as e:
        return {"status": e.code, "text": "", "finish_reason": None, "in_tokens": 0,
                "out_tokens": 0, "elapsed": round(time.time()-start, 2),
                "error": f"HTTP {e.code}"}
    cand = (data.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []))
    usage = data.get("usageMetadata", {})
    return {"status": status, "text": text, "finish_reason": cand.get("finishReason"),
            "in_tokens": usage.get("promptTokenCount", 0),
            "out_tokens": usage.get("candidatesTokenCount", 0),
            "elapsed": round(time.time()-start, 2), "error": None}

def ask(prompt, model=PRIMARY, mock_sequence=None, max_tokens=None, system=None):
    """Task-level: max MAX_CALLS total, 503 backoff retry, timeout fallback,
    401/403/429 stop immediately, 404 = model/config error."""
    log = []
    models = [model, model, FALLBACK] if model == PRIMARY else [model, FALLBACK, FALLBACK]
    total_tokens = 0
    for attempt in range(MAX_CALLS):
        m = models[attempt]
        mock = mock_sequence[attempt] if mock_sequence and attempt < len(mock_sequence) else None
        try:
            r = call_once(prompt, m, mock=mock, max_tokens=max_tokens, system=system)
        except TimeoutError:
            r = {"status": None, "text": "", "finish_reason": None, "in_tokens": 0,
                 "out_tokens": 0, "elapsed": TIMEOUT, "error": "timeout"}
        r["model"] = m
        r["attempt"] = attempt + 1
        r["fallback_used"] = m == FALLBACK and model == PRIMARY
        total_tokens += r["in_tokens"] + r["out_tokens"]
        log.append(r)
        if r["status"] in STOP_CODES:
            return {"ok": False, "state": "STOPPED", "reason": f"HTTP {r['status']} immediate stop",
                    "log": log, "total_tokens": total_tokens}
        if r["status"] == 404:
            return {"ok": False, "state": "CONFIG_ERROR", "reason": "HTTP 404 model/config error",
                    "log": log, "total_tokens": total_tokens}
        if r["status"] == 200 and r["text"]:
            incomplete = r["finish_reason"] not in (None, "STOP")
            return {"ok": True, "state": "INCOMPLETE" if incomplete else "COMPLETE",
                    "text": r["text"], "finish_reason": r["finish_reason"],
                    "log": log, "total_tokens": total_tokens}
        if total_tokens >= MAX_TOTAL_TOKENS:
            return {"ok": False, "state": "TOKEN_LIMIT", "log": log, "total_tokens": total_tokens}
        if r["status"] in (500,502,503,504) and attempt < MAX_CALLS - 1:
            time.sleep(2 ** attempt)  # limited backoff: 1s, 2s
    return {"ok": False, "state": "FAILED", "reason": "max calls reached",
            "log": log, "total_tokens": total_tokens}

MODES={"fast":("gemini-flash-lite-latest",2000,""),"deep":("gemini-flash-latest",4096,"你是深度推理顧問，繁體中文，區分事實推論假設。"),"verify":("gemini-flash-latest",4096,"你是紅隊審查員，挑戰結論，揪出未驗證假設、邏輯漏洞、數據矛盾與遺漏風險，繁體中文。"),"evolve":("gemini-flash-latest",4096,"你是自我升級覆盤專家，產出精簡可執行的技能鍛造與規則優化提案，繁體中文。")}
if __name__ == "__main__":
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument("--mode",choices=MODES,default="fast"); ap.add_argument("--model"); ap.add_argument("--system",default=""); ap.add_argument("--json",action="store_true"); ap.add_argument("--max-tokens",type=int); ap.add_argument("prompt"); ap.add_argument("model_pos",nargs="?")
    a=ap.parse_args(); model,mt,sysp=MODES[a.mode]; model=a.model or a.model_pos or model; mt=a.max_tokens or mt
    result=ask(a.prompt,model,max_tokens=mt,system=(sysp+" "+a.system).strip() or None)
    result["max_output_tokens"]=mt
    if a.json: print(json.dumps(result,ensure_ascii=False))
    elif result["ok"]:
        print(result["text"])
        if any(x.get("fallback_used") for x in result["log"]): print("[fallback_used]",file=sys.stderr)
        if result.get("finish_reason")=="MAX_TOKENS": print("[MAX_TOKENS truncated]",file=sys.stderr)
    else:
        print(json.dumps(result,ensure_ascii=False),file=sys.stderr); sys.exit(1)
