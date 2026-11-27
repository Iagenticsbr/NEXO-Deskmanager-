# -*- coding: utf-8 -*-
"""Chama o Motor ao vivo e lista as recomendacoes + manchete e KPIs do painel (via API ao vivo)."""
import os, sys, json, time, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from local import Local
L = Local()
TK = L.ticket("4", "4")


def post(m, corpo):
    corpo = dict(corpo, ticket=TK)
    t = time.time()
    j = requests.post(L.urls[m], json=corpo, timeout=180).json()
    return j, time.time() - t


if "--sem-motor" not in sys.argv:
    r, s = post("motor", {"acao": "recalcular", "forcar": "S"})
    print("motor %.1fs:" % s, r.get("ok"), r.get("erro") or r.get("mensagem"), json.dumps(r.get("estado"), ensure_ascii=False))
r, s = post("api", {"acao": "recomendacoes"})
print("api recomendacoes %.1fs ok=%s erro=%s" % (s, r.get("ok"), r.get("erro")))
m = r.get("manchete") or {}
print("MANCHETE: %s %s em %s oportunidades (%s)" % (m.get("moeda"), m.get("valor"), m.get("n"), m.get("periodo")))
for c in r.get("recomendacoes") or []:
    print(" %-5s %3d %-12s %-60s | %-55s | end %10.2f eco %s-%s" % (c["prioridade"], c["score"], c["tipo"], c["titulo"], c["acao"][:55], c["enderecavel"], c["eco_min"], c["eco_max"]))
    print("       por que: %s [%s]" % (c["porque"], c["texto_fonte"]))
p, s = post("api", {"acao": "painel"})
print("painel %.1fs" % s, json.dumps(p.get("kpis"), ensure_ascii=False))
print("categorias:", [(c["categoria"], round(c["valor"])) for c in p.get("categorias") or []])
