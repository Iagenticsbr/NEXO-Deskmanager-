import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
rows = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "[TESTE REG]", "Ativo": "S", "Colunas": {"Chave": "on", "Fantasia": "on", "Email": "on"}}, timeout=60).json().get("root", [])
print("Clientes [TESTE REG] agora:", [(r["Chave"], r["Fantasia"]) for r in rows])
t6 = requests.post("https://api.desk.ms/TablesMaestro6/lista", headers=H, json={"Pesquisa": "NAOEXISTE", "Ativo": "1"}, timeout=60).json().get("root", [])
print("Table 6 com NAOEXISTE:", len(t6))
