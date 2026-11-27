# -*- coding: utf-8 -*-
"""POG: sonda SO LEITURA do 8533 (hmg) para copiar o padrao de iframe do Space. Mascara tokens."""
import re, sys
from r23_env import Amb
A = Amb(sys.argv[1] if len(sys.argv) > 1 else "hmg"); A.login()
d, f = A.pull(8533 if A.prefixo == "iagenticshmg" else 8238)
j = [x for x in f["config"] if x["name"] == "PARSE_External_MiniApp"][0]["jsonata"]
def mask(s): return re.sub(r"token=[A-Za-z0-9._-]+", "token=***", s).replace("\n", " ")
for k in ["createElement('iframe')", 'createElement("iframe")', "srcdoc", "hide_topbar", "atob(", ".src="]:
    for m in list(re.finditer(re.escape(k), j))[:2]:
        print(k, "::", mask(j[max(0, m.start() - 250):m.start() + 250])); print("---")
m = [x for x in f["config"] if x["name"] == "PARSE_MiniApp"][0]["jsonata"]
i = m.find("nx_b64")
print("MINIAPP::", mask(m[max(0, i - 1200):i + 200]))
