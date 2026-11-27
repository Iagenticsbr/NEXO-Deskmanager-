import json
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, "/Maestro", {"Chave": "8195"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
pd = next(b for b in fluxo["config"] if b["name"] == "PARSE_Dossie")
with open("_iag37_parse_dossie_atual.txt", "w", encoding="utf-8") as f:
    f.write(pd["jsonata"])
print("salvo, len=", len(pd["jsonata"]))
