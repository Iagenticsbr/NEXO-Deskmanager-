import json
from _dm_conn import login, api_post, HOST_ENV

t = login()
raw = api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
fluxo = json.loads(json.loads(raw)["TMaestro"]["Fluxo"])
blocos = {b["name"]: b for b in fluxo["config"]}
with open("_bugn_8162_aprovarrc_full.txt", "w", encoding="utf-8") as f:
    f.write(blocos["PARSE_Aprovar_RC"]["jsonata"])
print("gravado, len=", len(blocos["PARSE_Aprovar_RC"]["jsonata"]))
