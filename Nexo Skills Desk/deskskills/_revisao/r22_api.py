# -*- coding: utf-8 -*-
"""R22 (SO LEITURA): decodifica a pagina que o Painel recebe do 8923 e mostra a URL usada pelo fetch."""
import sys, json, base64, re, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
d, f, _ = dd.pull("8923"); m = d["TMaestro"]
rq = urllib.request.Request(m["Token"], data=json.dumps({"prefixo": "iagentics", "operador_cod": "4"}).encode(), headers={"Content-Type": "application/json"})
j = json.loads(urllib.request.urlopen(rq, context=ssl.create_default_context(), timeout=60).read())
h = base64.b64decode(j["base64"]).decode()
print("API:", [x[:75] + "..." for x in re.findall(r'var API="([^"]*)"', h)])
print("fetch:", [x[:100] for x in re.findall(r"fetch\([^)]{0,100}", h)])
