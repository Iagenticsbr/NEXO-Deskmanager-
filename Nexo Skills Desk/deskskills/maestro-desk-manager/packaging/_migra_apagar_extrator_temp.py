import json
from _dm_conn import login, _req, HOST_ENV

t = login()
with open("_extrator_temp_info.json", "r", encoding="utf-8") as f:
    info = json.load(f)
chave = info["chave"]

body = "Dados=" + json.dumps({"Chave": chave})
out = _req(HOST_ENV + "/Maestro", data="Dados=" + __import__("urllib.parse", fromlist=["quote"]).quote(json.dumps({"Chave": chave})),
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="DELETE")
print("DELETE resp:", out[:200])
