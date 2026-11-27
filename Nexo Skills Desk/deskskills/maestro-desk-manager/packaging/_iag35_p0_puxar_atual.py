import json
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, "/Maestro", {"Chave": "8162"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
with open("_iag35_8162_atual.json", "w", encoding="utf-8") as f:
    json.dump(fluxo, f, ensure_ascii=False, indent=2)
ph = next(b for b in fluxo["config"] if b["name"] == "PARSE_Page_Html")
with open("_iag35_page_html_atual.txt", "w", encoding="utf-8") as f:
    f.write(ph["jsonata"])
print("salvo, len=", len(ph["jsonata"]))
