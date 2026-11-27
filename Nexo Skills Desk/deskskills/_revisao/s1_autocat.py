# -*- coding: utf-8 -*-
"""S1c: lista auto-categorias e sub-categorias (so leitura)."""
import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
A = Amb(sys.argv[1] if len(sys.argv) > 1 else "iagentics"); tk = A.login()
H = {"Authorization": tk, "Content-Type": "application/json"}
r = requests.post("https://api.desk.ms/AutoCategorias/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Ordem": [{"Coluna": "Assunto", "Direcao": "true"}]}, timeout=60).json()
print("autocat total", r.get("total"))
for x in r.get("root") or []:
    print(" ", x.get("Chave"), "|", x.get("Assunto"), "|", [g.get("text") for g in x.get("NomeGrupo") or []] if isinstance(x.get("NomeGrupo"), list) else x.get("NomeGrupo"), "| portal", x.get("Portal"), "| aprov", x.get("Aprovacao"))
s = requests.post("https://api.desk.ms/SubCategorias/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Ordem": [{"Coluna": "SubCategoria", "Direcao": "true"}]}, timeout=60).json()
print("subcat total", s.get("total"))
for x in (s.get("root") or [])[:40]:
    print(" ", {k: x.get(k) for k in list(x.keys())[:6]})
