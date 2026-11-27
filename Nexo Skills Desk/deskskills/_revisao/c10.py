import sys, json, requests, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
t0 = time.time()
r = requests.post("https://api.desk.ms/TablesMaestro28/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=60)
print("lista 28:", r.status_code, r.text[:300], "%.1fs" % (time.time() - t0))
r = requests.post("https://api.desk.ms/TablesMaestro28", headers=H, json={"Chave": 1365}, timeout=30)
print("singular 1365:", r.text[:200])
