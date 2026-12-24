#!/usr/bin/env python3
import json,sys,urllib.request,urllib.error
def ask(prompt,model="Qwen3.8-27B"):
 body=json.dumps({"model":model,"messages":[{"role":"user","content":prompt}],"max_tokens":2000}).encode()
 req=urllib.request.Request("https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions",data=body,headers={"Content-Type":"application/json","User-Agent":"Mozilla/5.0 Chrome/131.0"})
 try:
  with urllib.request.urlopen(req,timeout=90) as r: data=json.load(r)
 except urllib.error.HTTPError as e:
  print(f"HTTP {e.code}",file=sys.stderr); sys.exit(1)
 print(data["choices"][0]["message"]["content"])
if __name__=="__main__":
 ask(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else "Qwen3.8-27B")
