# -*- coding: utf-8 -*-
"""R26 (SO LEITURA): baixa o HTML publicado do Nexo Manager (como o Painel abre) para inspecao."""
import os, sys, json, base64, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
AQUI = os.path.dirname(os.path.abspath(__file__))
st = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json")))
d, f, _ = dd.pull(st["chave"]); URL = d["TMaestro"]["Token"]
rq = urllib.request.Request(URL, data=json.dumps({"prefixo": "iagentics", "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}).encode(), headers={"Content-Type": "application/json"})
x = json.loads(urllib.request.urlopen(rq, context=ssl.create_default_context(), timeout=60).read())
html = base64.b64decode(x["base64"]).decode("utf-8", "replace")
open(os.path.join(AQUI, "r26_manager_live.html"), "w", encoding="utf-8").write(html)
print("ok", len(html))
