# -*- coding: utf-8 -*-
"""So leitura: quem tem perfil de Compras no Nexo do hmg e quais RFQs com proposta servem para o teste manual
(requisitante = e-mail em T26.Campo52)."""
import json
from _nx import Nexo
N = Nexo("hmg")
m = N.sign(N.master, "Master")
r = N.call("minhas", {"acao": "ListarPerfis", "ctx": m})
pf = [p for p in json.loads(r.get("perfis_json") or "[]") if p.get("ativo") and "@teste.local" not in str(p.get("email"))]
print("PERFIS ATIVOS (sem os de teste):")
for p in pf:
    print("  ", p.get("email"), p.get("perfis"))
print("masters por constante:", N.masters)
d = json.loads(N.call("rfq", {"acao": "Listar", "ctx": m}).get("dados_json") or "{}")
print("\nRFQs COM PROPOSTA:")
for q in d.get("rfqs", []):
    if not q.get("propostas"):
        continue
    t = N.um(26, q["chave"])
    st = N.call("minhas", {"acao": "ParecerTecnico", "op": "consultar", "chaveRFQ": q["rfq"], "ctx": m})
    sd = json.loads(st.get("dados_json") or "{}")
    print("  ", q["rfq"], "|", q.get("item"), "|", q.get("status"), "| categoria", t.get("Campo38"), "| requisitante", t.get("Campo52"),
          "| parecer:", sd.get("status") if sd.get("existe") else "nenhum")
