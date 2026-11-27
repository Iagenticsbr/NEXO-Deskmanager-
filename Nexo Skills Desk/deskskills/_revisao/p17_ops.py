import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_API
import urllib.request
t = login()
H = {"Authorization": t, "Content-Type": "application/json"}
import requests
r = requests.post("https://api.desk.ms/Operadores/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Nome": "on", "Sobrenome": "on", "Email": "on", "GrupoPrincipal": "on"}}, timeout=30)
rows = (r.json() or {}).get("root") or []
print(len(rows))
for x in rows:
    print(x.get("Chave"), "|", x.get("Nome"), x.get("Sobrenome"), "|", x.get("Email"), "|", x.get("GrupoPrincipal"))
