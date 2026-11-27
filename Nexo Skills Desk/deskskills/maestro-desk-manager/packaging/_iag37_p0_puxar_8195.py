import json
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
with open("_iag37_8195_atual.json", "w", encoding="utf-8") as f:
    json.dump(fluxo, f, ensure_ascii=False, indent=2)
nomes = [b.get("name") for b in fluxo["config"]]
print("blocos:", nomes)
