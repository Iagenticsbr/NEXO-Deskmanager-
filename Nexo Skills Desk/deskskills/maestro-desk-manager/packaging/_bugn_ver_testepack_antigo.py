import json, requests
from _dm_conn import login, HOST_API

t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
r = requests.post(HOST_API + "/TablesMaestro1/lista", headers=H, json={"Pesquisa": "TESTEPACK1786380", "Ativo": "1"}, timeout=20)
rows = (r.json() or {}).get("root", [])
out = []
for x in rows:
    out.append("Chave=%s RC=%s Item=%s Status=%s" % (x.get("Chave"), x.get("Campo26"), x.get("Campo27"), x.get("Campo33")))
with open("_bugn_ver_testepack.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\n".join(out))
