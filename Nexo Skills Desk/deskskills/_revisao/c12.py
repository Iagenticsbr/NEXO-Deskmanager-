import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
rows = requests.post("https://api.desk.ms/TablesMaestro11/lista", headers=H, json={"Pesquisa": "", "Ativo": "1"}, timeout=30).json().get("root") or []
for r in rows:
    print({k: str(r.get(k))[:40] for k in ("Chave", "Campo26", "Campo27", "Campo28", "Campo29", "Campo30", "Campo31", "Campo1", "Campo41", "Campo35", "Campo37")})
