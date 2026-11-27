import sys, json, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
t = login()
d = json.loads(api_post(t, "/Maestro", {"Chave": "8197"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
URL = d["TMaestro"]["Token"]
r = urllib.request.Request(URL, data=json.dumps({"acao": "ListarPedidos"}).encode(), headers={"Content-Type": "application/json"}, method="POST")
body = urllib.request.urlopen(r, context=ssl.create_default_context(), timeout=90).read().decode("utf-8", "replace")
print(body[:1500])
f = json.loads(d["TMaestro"]["Fluxo"])
print([p for p in f["tree"].split(";") if "ListarPedidos" in p or "CASE_Classificar" in p])
