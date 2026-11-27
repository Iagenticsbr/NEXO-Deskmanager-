# -*- coding: utf-8 -*-
"""POG: sonda SO LEITURA de um Maestro de tela filho do Nexo (estrutura + como o GET e servido). Mascara tokens."""
import re, sys, json, requests
from r23_env import Amb
A = Amb("hmg"); A.login()
ch = sys.argv[1] if len(sys.argv) > 1 else "8543"
d, f = A.pull(ch)
print("tree:", f.get("tree"))
for b in f["config"]:
    print(b["name"], {k: (v[:120] if isinstance(v, str) else v) for k, v in b.items() if k != "name"})
g = d["TMaestro"]["TokenGet"]
r = requests.get(g, timeout=60)
print("GET status", r.status_code, r.headers.get("content-type"), len(r.text), repr(r.text[:80]))
