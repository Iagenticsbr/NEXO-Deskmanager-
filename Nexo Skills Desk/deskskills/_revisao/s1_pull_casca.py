# -*- coding: utf-8 -*-
"""S1e: puxa a casca viva (PARSE_External_MiniApp) e o MiniApp do NEXO para s1_live/ (so leitura)."""
import sys, os, json, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r28_env import amb
os.makedirs(r"C:\Users\Bueno\Documents\deskskills\_revisao\s1_live", exist_ok=True)
for nome in sys.argv[1:] or ["iagentics", "hmg"]:
    A = amb(nome)
    ch = [m["Chave"] for m in A.lista("/Maestro") if m.get("Nome") == "NEXO"][0]
    d, f = A.pull(ch)
    for b in f["config"]:
        if b["name"] in ("PARSE_External_MiniApp", "PARSE_MiniApp"):
            open(r"C:\Users\Bueno\Documents\deskskills\_revisao\s1_live\%s_%s_%s.txt" % (A.prefixo, ch, b["name"]), "w", encoding="utf-8").write(b["jsonata"])
    print(A.prefixo, ch, "ok")
