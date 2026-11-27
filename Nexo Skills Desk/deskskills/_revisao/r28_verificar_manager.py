# -*- coding: utf-8 -*-
"""R28: confere o Nexo Manager publicado: pagina como o Painel recebe (operador 4) tem a aba Satisfacao, e a acao
mgr_agente/satisfacao responde para todos os ambientes cadastrados. So leitura."""
import os, sys, json, base64, re
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import requests
from r28_env import amb as conectar
st = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json"), encoding="utf-8"))
A = conectar("iagentics"); d, f = A.pull(st["chave"]); url = d["TMaestro"]["Token"]
j = requests.post(url, json={"prefixo": "iagentics", "operador_cod": st["operadores"].split(",")[0], "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, timeout=120).json()
h = base64.b64decode(j["base64"]).decode("utf-8")
tk = re.search(r'var TICKET="([^"]*)"', h).group(1)
print("pagina do Painel: aba Satisfacao =", 'id="mt_sat"' in h and "function gerarSat" in h, "| ticket =", bool(tk))
res = lambda r: r.get("resultado", r) if isinstance(r, dict) and "ok" not in r else r
amb = res(requests.post(url, json={"acao": "mgr_ambientes", "ticket": tk}, timeout=60).json())
falha = 0
for a in amb["ambientes"]:
    s = res(requests.post(url, json={"acao": "mgr_agente", "prefixo": a["prefixo"], "acao_agente": "satisfacao", "params": {"dias": 90}, "ticket": tk}, timeout=240).json())
    print("  %s: ok=%s respostas=%s erro=%s" % (a["prefixo"], s.get("ok"), s.get("respostas_total"), s.get("erro")))
    falha += s.get("ok") != "S"
s = res(requests.post(url, json={"acao": "mgr_agente", "prefixo": amb["ambientes"][0]["prefixo"], "acao_agente": "satisfacao", "params": {}}, timeout=60).json())
print("sem ticket negado =", s.get("ok") == "N")
sys.exit(1 if falha or s.get("ok") != "N" else 0)
