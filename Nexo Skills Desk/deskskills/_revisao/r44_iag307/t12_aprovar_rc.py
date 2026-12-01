# -*- coding: utf-8 -*-
"""Passo 2 do RFQ de teste: aprova a RC pela alcada (8530 'Aprovar', o mesmo da tela de Requisicoes), que gera a RFQ.
Uso: python t12_aprovar_rc.py <RC> [aprovador]"""
import json, sys, time
import requests
from _nx import Nexo
N = Nexo("hmg")
rc = sys.argv[1]
aprov = sys.argv[2] if len(sys.argv) > 2 else "Teste IAG-307 (automacao)"
url = str(N.A.pull("8530")[0]["TMaestro"]["Token"]).replace("&get=true", "")
r = requests.post(url, json={"acao": "Aprovar", "chave": rc, "aprovador": aprov, "motivo": "[TESTE] aprovacao para testar o parecer tecnico (IAG-307)"}, timeout=170)
print("Aprovar:", r.status_code, r.text[:300].replace("\n", " "))
time.sleep(3)
rfq = rc.replace("RC-", "RFQ-", 1)
d = N.call("rfq", {"acao": "Dossie", "chaveRFQ": rfq, "ctx": N.sign(N.master, "Master")})
q = json.loads(d.get("dossie_json") or "{}").get("rfq", {})
print("RFQ:", d.get("ok"), d.get("erro"), "|", q.get("rfq"), "| status", q.get("status"), "| requisitante", q.get("requisitante"), "| T26", q.get("chave"))
if q.get("chave"):
    print("T26 Campo52 (e-mail do requisitante):", N.um(26, q["chave"]).get("Campo52"))
