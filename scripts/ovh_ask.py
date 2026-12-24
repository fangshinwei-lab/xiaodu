#!/usr/bin/env python3
import json,sys,urllib.request,urllib.error
def ask(prompt,model="Qwen3.8-27B"):
 body=json.dumps({"model":model,"messages":[{"role":"user","content":prompt}],"max_tokens":2000}).encode()
 req=urllib.request.Request("https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions",data=body,headers={"Content-Type":"application/json","User-Agent":"Mozilla/5.0 Chrome/131.0"})
 try:
  with urllib.request.urlopen(req,timeout=90) as r: data=json.load(r)
 except urllib.error.HTTPError as e:
  print(f"HTTP {e.code}",file=sys.stderr); sys.exit(1)
 choices=data.get("choices") or []
 if not choices:
  print(json.dumps(data,ensure_ascii=False)[:500],file=sys.stderr); sys.exit(1)
 msg=choices[0].get("message") or {}
 content=msg.get("content") or msg.get("reasoning_content") or choices[0].get("text") or ""
 if not content:
  print(json.dumps(data,ensure_ascii=False)[:500],file=sys.stderr); sys.exit(1)
 print(content)
if __name__=="__main__":
 ask(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else "Qwen3.8-27B")
