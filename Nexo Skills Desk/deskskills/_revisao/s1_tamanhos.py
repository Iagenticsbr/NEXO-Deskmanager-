# -*- coding: utf-8 -*-
"""S1d: tamanhos dos fluxos (limite do PUT) e formato de data dos logs. So leitura."""
import sys, json, base64, urllib.parse, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r28_env import amb
A = amb("iagentics")
for ch in ("8923", "8238", "8936"):
    d, f = A.pull(ch)
    fj = json.dumps(f, ensure_ascii=False)
    b = base64.b64encode(urllib.parse.quote(fj, safe="").encode()).decode()
    print(ch, d["TMaestro"]["Nome"], "json", len(fj), "b64", len(b), [(x["name"], len(x.get("jsonata") or "")) for x in f["config"] if len(x.get("jsonata") or "") > 2000])
c, t = A.raw("POST", "/Logs/lista", "Chave=8238&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel")
j = json.loads(t)
for x in (j.get("root") or [])[:3]:
    print({k: (str(v)[:120]) for k, v in x.items()})
