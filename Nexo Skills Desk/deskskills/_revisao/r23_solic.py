# -*- coding: utf-8 -*-
"""R23 (SO LEITURA): solicitantes e clientes nos dois ambientes - de qual Cliente o solicitante do operador e."""
import sys, json, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from r23_env import Amb
import _dm_conn
def api(tok, path, body):
    return requests.post("https://api.desk.ms" + path, headers={"Authorization": tok, "Content-Type": "application/json"}, json=body, timeout=60).json()
H = Amb("hmg"); H.login()
for nome, tok in (("iagentics", _dm_conn.login()), ("hmg", H.tok)):
    print("=====", nome)
    u = api(tok, "/Usuarios/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "CodigoCliente": "on", "Cliente": "on", "Email": "on", "Nome": "on"}, "Ordem": []})
    rows = u.get("root") or []
    print(" solicitantes ativos:", u.get("total"), [(r.get("Chave"), r.get("Email"), r.get("CodigoCliente"), r.get("Cliente")) for r in rows[:12]])
    ops = api(tok, "/Operadores/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Email": "on", "Nome": "on"}, "Ordem": []})
    print(" operadores:", [(o.get("Chave"), o.get("Email")) for o in (ops.get("root") or [])][:12])
    for r in rows[:2]:
        d = api(tok, "/Usuarios", {"Chave": str(r.get("Chave"))})
        t = d.get("TUsuario") or d.get("TCliente") or {}
        print(" detalhe", r.get("Email"), {k: t.get(k) for k in ("Cliente", "Departamento", "Local", "CentroCusto")})
    c = api(tok, "/Clientes/lista", {"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "NomeFantasia": "on", "RazaoSocial": "on"}, "Ordem": [{"Coluna": "Chave", "Direcao": "true"}]})
    print(" clientes (primeiros):", c.get("total"), [(x.get("Chave"), x.get("NomeFantasia") or x.get("RazaoSocial")) for x in (c.get("root") or [])[:8]])
