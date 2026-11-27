# -*- coding: utf-8 -*-
"""S1f: subcategorias, tipos de categoria e a auto-categoria 7898 (modelo). So leitura."""
import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r28_env import amb
A = amb("iagentics"); H = {"Authorization": A.tok, "Content-Type": "application/json"}
s = requests.post("https://api.desk.ms/SubCategorias/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Ordem": [{"Coluna": "SubCategoria", "Direcao": "true"}]}, timeout=60).json()
print("subcat total", s.get("total"))
for x in s.get("root") or []:
    t = json.dumps(x, ensure_ascii=False)
    if "Sistema" in t or "Desk" in t or "Nexo" in t or "Compras" in t:
        print("  ", t[:300])
for ep in ("/CategoriaTipo/lista", "/CategoriasTipo/lista", "/TipoCategoria/lista", "/CategoriaTipos/lista"):
    r = requests.post("https://api.desk.ms" + ep, headers=H, json={"Pesquisa": "", "Ativo": "S", "Ordem": []}, timeout=40)
    print(ep, r.status_code, r.text[:600] if r.status_code == 200 else "")
a = requests.post("https://api.desk.ms/AutoCategorias", headers=H, json={"Chave": "7898"}, timeout=40).json()
print(json.dumps(a, ensure_ascii=False)[:3000])
a = requests.post("https://api.desk.ms/AutoCategorias", headers=H, json={"Chave": "7997"}, timeout=40).json()
print(json.dumps(a, ensure_ascii=False)[:1500])
