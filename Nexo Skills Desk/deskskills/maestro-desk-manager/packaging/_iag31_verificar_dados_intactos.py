import json, requests
from _dm_conn import login, HOST_API
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
r = requests.post(HOST_API + "/TablesMaestro5/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=20)
rows = (r.json() or {}).get("root", [])
row = rows[0]
with open("_iag31_check_dados_intactos.txt", "w", encoding="utf-8") as f:
    f.write("Campo26 (alcada_categoria_ativo, deve ser 'S'): %r\n" % row.get("Campo26"))
    f.write("Campo32 (aprovadores, deve ter os 3 nomes): %r\n" % (str(row.get("Campo32"))[:300]))
    f.write("Campo58 (novo campo, deve ser vazio/None ainda): %r\n" % row.get("Campo58"))
print("ok")
