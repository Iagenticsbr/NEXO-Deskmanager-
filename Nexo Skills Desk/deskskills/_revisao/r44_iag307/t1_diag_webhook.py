# -*- coding: utf-8 -*-
"""Task 1d: diagnostico pelo webhook (so leitura). A chave de API atual nao lista Tables (/lista -> 'Este metodo nao pode
ser acessado diretamente'), entao uso as acoes dos Maestros (que rodam com o token do CRON) e a rota singular.
- 8531 Listar (master) -> RFQs do hmg; Dossie de algumas -> propostas
- T26/T1 pela rota singular -> e-mail do requisitante (T1 Campo51) de cada RFQ"""
import json, os
from _nx import Nexo
from _env import OUT
N = Nexo("hmg")
m = N.sign(N.master, "Master")
r = N.call("rfq", {"acao": "Listar", "ctx": m})
print("Listar:", r.get("ok"), r.get("erro"))
dados = json.loads(r.get("dados_json") or "{}")
rfqs = dados.get("rfqs") or []
print("rfqs:", len(rfqs), "| chaves de cada rfq:", sorted(rfqs[0].keys()) if rfqs else "-")
saida = []
for q in rfqs[:40]:
    t26 = N.um(26, q.get("chave")) if q.get("chave") else {}
    rc = str(t26.get("Campo26") or q.get("rc") or "")
    saida.append({"rfq": q.get("rfq"), "chave26": q.get("chave"), "rc": rc, "status": q.get("status"), "req": t26.get("Campo34"),
                  "cat": t26.get("Campo38"), "propostas": q.get("propostas") if not isinstance(q.get("propostas"), list) else len(q.get("propostas"))})
for s in saida:
    print(s)
# Dossie das 5 primeiras com propostas
com = [s for s in saida if s["propostas"]][:5] or saida[:3]
for s in com:
    d = N.call("rfq", {"acao": "Dossie", "chaveRFQ": s["rfq"], "ctx": m})
    dj = json.loads(d.get("dossie_json") or "{}")
    s["dossie_props"] = [{"chave": p["chave"], "forn": p["fornecedor"], "chave_forn": p["chave_fornecedor"], "preco": p["preco"], "anexos": len(p["anexos"])} for p in dj.get("propostas", [])]
    s["dossie_forn"] = [{"chave": c["chave"], "nome": c["nome"], "status": c["status"]} for c in dj.get("fornecedores", [])]
    print("DOSSIE", s["rfq"], d.get("ok"), d.get("erro"), "| props", s["dossie_props"], "| forn", s["dossie_forn"])
json.dump({"rfqs": saida, "kpis": dados.get("kpis")}, open(os.path.join(OUT, "t1_diag_webhook.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
