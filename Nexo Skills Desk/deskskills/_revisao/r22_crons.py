# -*- coding: utf-8 -*-
"""R22 (SO LEITURA): crons (a quem estao ligados) + log de execucao da ultima chamada do 8923."""
import sys, json, re, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, raw_post, _req, HOST_ENV
t = login()
r = json.loads(api_post(t, "/CronMaestro/lista", {"Pesquisa": "", "Ativo": "", "Ordem": []}, extra={"App": "Panel", "Mobile": "false"}, host=HOST_ENV))
for c in r.get("root") or []:
    d = json.loads(raw_post(t, "/CronMaestro", {"Chave": c["Chave"], "OrigemID": "", "App": "Panel"}, host=HOST_ENV))
    tm = d.get("TCronMaestro") or {}
    print(c["Chave"], tm.get("Nome"), "| Tipo", tm.get("Tipo"), "| CodMaestro", tm.get("CodMaestro"), "| chaves:", [k for k in tm.keys()][:20], "| TCron:", d.get("TCron"))
raw = _req(HOST_ENV + "/Logs/lista", data="Chave=8923&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel",
           headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"})
x = json.loads(raw)["root"][0]
for u in re.findall(r'href="([^"]+)"', x["Descricao"].replace("\\/", "/")):
    if "log.info" in u:
        b = urllib.request.urlopen(u, context=ssl.create_default_context(), timeout=30).read().decode("utf-8", "replace")
        print("LOG", x["Hora"], re.sub(r"[A-Za-z0-9_\-#]{30,}", "<tok>", re.sub(r"\s+", " ", b))[:1500])
