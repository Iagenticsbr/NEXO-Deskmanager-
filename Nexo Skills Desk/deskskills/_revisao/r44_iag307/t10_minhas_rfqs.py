# -*- coding: utf-8 -*-
"""So leitura: RFQs e RCs sem RFQ de um requisitante no hmg. Uso: python t10_minhas_rfqs.py [email]"""
import json, sys
from _nx import Nexo
N = Nexo("hmg")
em = (sys.argv[1] if len(sys.argv) > 1 else "gustavo.mattioli@iagenticsbr.com").lower()
m = N.sign(N.master, "Master")
d = json.loads(N.call("rfq", {"acao": "Listar", "ctx": m}).get("dados_json") or "{}")
print("RFQs no Listar:", len(d.get("rfqs", [])), "| chaves de rcs_sem_rfq:", sorted((d.get("rcs_sem_rfq") or [{}])[0].keys()) if d.get("rcs_sem_rfq") else "-")
for q in d.get("rfqs", []):
    t = N.um(26, q["chave"])
    if str(t.get("Campo52", "")).lower() != em:
        continue
    st = json.loads(N.call("minhas", {"acao": "ParecerTecnico", "op": "consultar", "chaveRFQ": q["rfq"], "ctx": m}).get("dados_json") or "{}")
    print("RFQ", q["rfq"], "|", q.get("item"), "|", q.get("status"), "| propostas", q.get("propostas"), "| parecer", st.get("status") if st.get("existe") else "nenhum")
for rc in d.get("rcs_sem_rfq", []):
    print("RC sem RFQ:", json.dumps(rc, ensure_ascii=False)[:300])
mq = N.call("minhas", {"acao": "ListarMinhasRequisicoes", "ctx": N.sign(em, "gustavo mattioli")})
for g in json.loads(mq.get("requisicoes_json") or "[]"):
    print("Minha RC:", g.get("rc"), "|", g.get("status"), "|", [i.get("item") for i in g.get("itens", [])][:2], "| pacote", g.get("pacote"))
