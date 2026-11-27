import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, HOST_API, _req
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
HDR = {"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
for tid in (26, 11):
    j = json.loads(_req(HOST_API + "/TablesCMaestro", data="Chave=%06d&OrigemID=&App=Panel" % tid, headers=HDR, method="POST"))
    print(tid, [(c["name"], c["label"]) for c in j["TColunas"]][:30])
    rows = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30).json().get("root") or []
    print(" linhas:", len(rows))
rows = requests.post("https://api.desk.ms/TablesMaestro26/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30).json().get("root") or []
from collections import Counter
for k in ("Campo33", "Campo35", "Campo36", "Campo30", "Campo41"):
    print(k, Counter(str(r.get(k, ""))[:30] for r in rows).most_common(5))
