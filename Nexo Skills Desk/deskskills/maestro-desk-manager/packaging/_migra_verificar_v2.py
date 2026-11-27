import json, urllib.parse
from _dm_conn import login, _req, HOST_API

t = login()
body = "Chave=000026&OrigemID=&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="POST")
j = json.loads(out)
print("Titulo:", j["TTableCMaestro"]["Titulo"], "| Chave:", j["TTableCMaestro"]["Chave"])
print("Total colunas:", len(j["TColunas"]))
for c in j["TColunas"]:
    print(" ", c["name"], "->", c["label"])
with open("_schema_000026.json", "w", encoding="utf-8") as f:
    json.dump(j, f, ensure_ascii=False, indent=2)
