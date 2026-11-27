import json, requests
from _dm_conn import login, HOST_ENV, api_post

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
token_webhook = d["TMaestro"]["Token"]

r = requests.post(token_webhook, headers={"Content-Type": "application/json"}, json={"acao": "ListarRegistros"}, timeout=30)
with open("_iag179_listarregistros_bruto.txt", "w", encoding="utf-8") as f:
    f.write("STATUS=%d\n\n%s" % (r.status_code, r.text[:3000]))
print("salvo, status=", r.status_code, "len=", len(r.text))
