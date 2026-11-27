# -*- coding: utf-8 -*-
"""SO LEITURA: operador rbueldo no cvhhmg (perfil), perfis de administrador, e qual operador as chaves usam."""
import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
A = Amb("cvhhmg"); A.login()
def api(p, b):
    return requests.post("https://api.desk.ms" + p, headers={"Authorization": A.tok, "Content-Type": "application/json"}, json=b, timeout=60).json()
for q in ("rbueldo", "ronaldo", "bueno", "iagentics"):
    r = api("/Operadores/lista", {"Pesquisa": q, "Ativo": "", "Colunas": {"Chave": "on", "Nome": "on", "Sobrenome": "on", "Email": "on", "Login": "on", "Ativo": "on"}, "Ordem": []})
    for o in (r.get("root") or [])[:5]:
        d = api("/Operadores", {"Chave": str(o.get("Chave"))}).get("TOperador") or {}
        print(q, "->", o.get("Chave"), o.get("Nome"), o.get("Sobrenome"), o.get("Email"), "| login:", d.get("Login") or d.get("LoginAd"),
              "| perfil:", json.dumps(d.get("Perfil") or d.get("CodPerfil") or d.get("PerfilOperador"), ensure_ascii=False)[:120],
              "| ativo:", d.get("Ativo") or o.get("Ativo"), "| api:", {k: ("<set>" if v else v) for k, v in d.items() if "api" in k.lower() or "chave" in k.lower()})
pf = []
for o in ([], [{"Coluna": "Chave", "Direcao": "true"}]):
    r = A.post("/PerfilOperador/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": o}, App="Panel", Mobile="false")
    pf += r.get("root") or []
vis = {}
for x in pf: vis[x.get("Chave")] = x.get("Nome") or x.get("Descricao")
print("perfis c/ 'Admin':", sorted([(k, v) for k, v in vis.items() if "dmin" in str(v)]))
print("total perfis vistos:", len(vis))
