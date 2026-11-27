# -*- coding: utf-8 -*-
"""SO LEITURA no iagenticshmg: Vinicius existe? operadores atuais (perfil, grupo, licenca), perfis Nexo atuais."""
import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
A = Amb("hmg"); A.login()
def api(p, b):
    return requests.post("https://api.desk.ms" + p, headers={"Authorization": A.tok, "Content-Type": "application/json"}, json=b, timeout=60).json()
EM = "vinicius.ferreira@iagentics.com.br"
r = api("/Operadores/lista", {"Pesquisa": "", "Ativo": "", "Colunas": {"Chave": "on", "Nome": "on", "Sobrenome": "on", "Email": "on", "Ativo": "on"}, "Ordem": []})
ops = r.get("root") or []
print("operadores:", r.get("total"))
for o in ops:
    d = api("/Operadores", {"Chave": str(o.get("Chave"))}).get("TOperador") or {}
    print(" ", o.get("Chave"), o.get("Nome"), o.get("Sobrenome"), o.get("Email"), "| login", d.get("Login"), "| perfil", d.get("Perfil"),
          "| grupo", d.get("GrupoPrincipal"), "| admin", d.get("Admin"), "| acesso", d.get("Acesso"), "| ms", d.get("Microsoft"),
          "| lic", {k: v for k, v in d.items() if k.startswith("Lic")})
u = api("/Usuarios/lista", {"Pesquisa": EM, "Ativo": "", "Colunas": {"Chave": "on", "Email": "on", "Nome": "on", "Cliente": "on"}, "Ordem": []})
print("solicitante Vinicius:", [x for x in (u.get("root") or []) if str(x.get("Email", "")).lower() == EM])
d, f = A.pull(8545)
CST = {c["key"]: c["value"] for c in f.get("constants", [])}
print("8545 nome:", d["TMaestro"].get("Nome"))
d2, f2 = A.pull(8533)
C2 = {c["key"]: c["value"] for c in f2.get("constants", [])}
print("NX_MASTERS hmg:", C2.get("CST_NX_MASTERS"))
