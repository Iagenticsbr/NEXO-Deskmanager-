import json, requests
from _dm_conn import login, HOST_ENV, api_post

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tok = json.loads(raw)["TMaestro"]["Token"]

r = requests.post(tok, headers={"Content-Type": "application/json"}, json={"case": "listar_aprovadores"}, timeout=30)
print("Status:", r.status_code)
try:
    print(json.dumps(r.json(), ensure_ascii=False, indent=2))
except Exception:
    print(r.text[:500])
