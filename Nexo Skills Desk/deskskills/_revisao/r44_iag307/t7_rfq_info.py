# -*- coding: utf-8 -*-
"""So leitura: estado de uma RFQ no hmg (dossie + T26 + convites T6 pela rota singular). Uso: python t7_rfq_info.py <RFQ>"""
import json, sys
from _nx import Nexo
N = Nexo("hmg")
rfq = sys.argv[1]
m = N.sign(N.master, "Master")
d = N.call("rfq", {"acao": "Dossie", "chaveRFQ": rfq, "ctx": m})
print("Dossie:", d.get("ok"), d.get("erro"))
dj = json.loads(d.get("dossie_json") or "{}")
q = dj.get("rfq", {})
t26 = N.um(26, q.get("chave")) if q.get("chave") else {}
print("RFQ:", json.dumps({k: q.get(k) for k in ("chave", "rfq", "rc", "item", "qtd", "valor", "status", "requisitante", "categoria", "unidade")}, ensure_ascii=False))
print("T26 Campo52 (e-mail do requisitante):", t26.get("Campo52"))
print("Propostas:", [{"chave": p["chave"], "forn": p["fornecedor"], "preco": p["preco"], "status": p["status"]} for p in dj.get("propostas", [])])
for c in dj.get("fornecedores", []):
    t6 = N.um(6, c["chave"])
    print("Convite:", c["chave"], c["nome"], c["email"], c["status"], "| token no T6:", "sim" if str(t6.get("Campo35") or "") else "nao",
          "| campos T6:", sorted(k for k, v in t6.items() if v not in ("", None)))
