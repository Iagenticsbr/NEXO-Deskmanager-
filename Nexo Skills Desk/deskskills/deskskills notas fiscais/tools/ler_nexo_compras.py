# -*- coding: utf-8 -*-
"""SO LEITURA: baixa a casca do Nexo Compras (Maestro 8238) e os embeds 000004/000016
para copiar a identidade visual e o jeito de entrar pelo Space. Nada e gravado no Desk."""
import os, json, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, RAIZ

OUT = os.path.join(RAIZ, "_ref_nexo")
os.makedirs(OUT, exist_ok=True)
A = Amb()
d, fluxo = A.pull("8238")
blocos = {b["name"]: b for b in fluxo.get("config", [])}
resumo = []
for nome, b in blocos.items():
    js = b.get("jsonata") or ""
    resumo.append({"name": nome, "type": b.get("type"), "len": len(js), "keys": sorted(b.keys())})
    if js:
        ext = ".py.txt" if js.startswith("#python") else ".txt"
        open(os.path.join(OUT, "8238_" + nome + ext), "w", encoding="utf-8").write(js)
estrutura = {k: v for k, v in fluxo.items() if k != "config"}
json.dump({"blocos": resumo, "fluxo_sem_config": estrutura,
           "conexoes": [{kk: vv for kk, vv in b.items() if kk != "jsonata"} for b in fluxo.get("config", [])]},
          open(os.path.join(OUT, "8238_estrutura.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for ch in ("000004", "000016"):
    e = A.um("/EmbedMaestro", ch)
    json.dump(e, open(os.path.join(OUT, "embed_%s.json" % ch), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("blocos:", [(r["name"], r["type"], r["len"]) for r in resumo])
