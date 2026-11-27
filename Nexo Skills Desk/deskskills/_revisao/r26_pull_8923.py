# -*- coding: utf-8 -*-
"""R26 (SO LEITURA): baixa o fluxo publicado do 8923 (Nexo Manager) e mostra as regras de exclusao do inventario."""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb
A = Amb("iagentics"); A.login()
d, fl = A.pull(8923)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r26_8923_fluxo.json")
json.dump(fl, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
txt = json.dumps(fl, ensure_ascii=False)
for k in ("SELF_CHAVE = ", "SELF_NOMES = ", "NAO_MIGRAR_MAESTROS = ", "NAO_MIGRAR_TABLE = ", "not in NAO_MIGRAR_MAESTROS", "!= SELF_CHAVE"):
    for m in re.finditer(re.escape(k), txt):
        print(repr(txt[m.start(): m.start() + 110]).encode("ascii", "replace").decode())
print("blocos:", [c.get("name") or c.get("nome") or c.get("id") for c in (fl.get("config") or [])][:40])
