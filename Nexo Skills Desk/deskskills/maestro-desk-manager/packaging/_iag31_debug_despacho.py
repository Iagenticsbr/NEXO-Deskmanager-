import json
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
pa = next(b for b in fluxo["config"] if b["name"] == "PARSE_App")
jz = pa["jsonata"]
idx = jz.find('caso = clean(begin.get("case")')
with open("_iag31_despacho_atual.txt", "w", encoding="utf-8") as f:
    f.write(jz[max(0,idx-200):idx+600])
print("salvo, idx=", idx)
