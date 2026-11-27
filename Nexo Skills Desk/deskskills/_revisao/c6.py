import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
for pes in ["", "PERFIL:ronaldo.bueno@iagentics.com.br", "PerfilAcesso"]:
    r = requests.post("https://api.desk.ms/TablesMaestro21/lista", headers=H, json={"Pesquisa": pes, "Ativo": "1"}, timeout=40).json()
    root = r.get("root") or []
    print(repr(pes), "total=", r.get("total"), "len=", len(root), "perfil-events=", sum(1 for x in root if x.get("Campo27") == "PerfilAcesso"))
# tokens
for ch in ["8784", "8704", "8162"]:
    sys.path.insert(0, ".")
from dm_deploy import pull
for ch in ["8784", "8704", "8162"]:
    d, f, _ = pull(ch, t)
    tm = d["TMaestro"]
    print(ch, "Token:", tm["Token"][:60] + "...", "| TokenGet endswith:", tm["TokenGet"][-20:])
