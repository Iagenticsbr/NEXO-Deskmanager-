# -*- coding: utf-8 -*-
"""R17: semantica de atualizacao da API de Clientes (com fornecedores de TESTE que sao apagados no fim)."""
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
U = "https://api.desk.ms/Clientes"
criados = []


def key_of(resp):
    t = resp.text.strip().strip('"')
    try:
        j = resp.json()
        if isinstance(j, dict):
            for k in ("Chave", "chave", "key"):
                if j.get(k):
                    return str(j[k])
        return str(j).strip('"')
    except Exception:
        return t


try:
    r = requests.put(U, headers=H, json={"TCliente": {"Chave": "", "Juridico": "S", "Fornecedor": "on", "Fantasia": "[TESTE REG] Forn Upd A", "RazaoSocial": "[TESTE REG] Forn Upd A", "Email": "upd.a@teste.local", "Cnpj": "11.222.333/0001-81", "Observacoes": "Categoria: TI e Tecnologia"}}, timeout=60)
    ka = key_of(r); criados.append(ka)
    print("criado A:", r.status_code, ka)
    g = requests.post(U, headers=H, json={"Chave": ka}, timeout=60).json().get("TCliente", {})
    print("A antes  :", {k: g.get(k) for k in ("Fantasia", "RazaoSocial", "Email", "Cnpj", "Fornecedor", "Juridico", "Observacoes")})
    # 1) parcial: so Chave + Observacoes
    r2 = requests.put(U, headers=H, json={"TCliente": {"Chave": ka, "Observacoes": "Categoria: TI e Tecnologia\nDescricao: Revende notebooks e perifericos"}}, timeout=60)
    g2 = requests.post(U, headers=H, json={"Chave": ka}, timeout=60).json().get("TCliente", {})
    print("PUT parcial :", r2.status_code, r2.text[:60], "->", {k: g2.get(k) for k in ("Fantasia", "RazaoSocial", "Email", "Cnpj", "Fornecedor", "Observacoes")})
    # 2) completo: TCliente lido + Observacoes novas
    full = dict(g2); full["Observacoes"] = "Categoria: TI e Tecnologia\nDescricao: Revende notebooks, desktops e servidores"
    r3 = requests.put(U, headers=H, json={"TCliente": full}, timeout=60)
    g3 = requests.post(U, headers=H, json={"Chave": ka}, timeout=60).json().get("TCliente", {})
    print("PUT completo:", r3.status_code, r3.text[:60], "->", {k: g3.get(k) for k in ("Fantasia", "RazaoSocial", "Email", "Cnpj", "Fornecedor", "Observacoes")})
    print("campos do TCliente:", sorted(g3.keys())[:40])
finally:
    for k in criados:
        rr = requests.delete(U, headers=H, json={"Chave": k}, timeout=60)
        print("limpeza", k, rr.status_code)
    rows = requests.post(U + "/lista", headers=H, json={"Pesquisa": "[TESTE REG] Forn Upd", "Ativo": "S", "Colunas": {"Chave": "on", "Fantasia": "on"}}, timeout=60).json().get("root", [])
    print("residuo:", len(rows))
