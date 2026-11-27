import json
from _dm_conn import login, api_post, HOST_ENV
t = login()
raw = api_post(t, "/Maestro", {"Chave": "8495"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
tm = json.loads(raw)["TMaestro"]
f = json.loads(tm["Fluxo"])
n25 = sum(1 for b in f["config"] if "TablesMaestro25" in (b.get("jsonata") or ""))
nsnap = sum(1 for b in f["config"] if "_snap_to_cfg" in (b.get("jsonata") or ""))
nold = sum(1 for b in f["config"] if "rows = _rows(H, 8)\n  return rows[0]" in (b.get("jsonata") or ""))
print("versao:", tm.get("Versao"))
print("blocos com TablesMaestro25:", n25)
print("blocos com _snap_to_cfg (nova _cfg):", nsnap)
print("blocos com _cfg antiga:", nold)
# amostra do inicio da _cfg no PARSE_Mapa
b = next(x for x in f["config"] if x["name"] == "PARSE_Mapa")
i = b["jsonata"].find("def _cfg")
print("--- PARSE_Mapa _cfg (150 chars) ---")
print(b["jsonata"][i:i+150])
