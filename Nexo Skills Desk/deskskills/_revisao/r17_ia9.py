# -*- coding: utf-8 -*-
"""R17: bisseccao - qual conteudo faz a IA do Desk devolver null? (1 candidato por vez)"""
import sys, json, time, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
S = 'Escolha ate 3 fornecedores da lista que vendem o item. Responda SOMENTE JSON valido em uma linha, sem markdown: {"ids":[numeros]}'
rows = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "Observacoes": "on"}}, timeout=120).json().get("root", [])
forn = [c for c in rows if str(c.get("Fornecedor", "")).upper() == "S"]


def tenta(u):
    r = requests.post(URL, headers=H, json={"system": S, "user": u}, timeout=120)
    return '"response"' in r.text, r.text[:80]


ok_ = ["a"]
print("== cada fornecedor sozinho (nome | descricao generica) ==")
res = {}
for c in forn[:24:2]:
    u = "Item: Notebook corporativo\nLista:\n%s | %s | Vende notebooks e informatica" % (c["Chave"], c["Fantasia"])
    ok, t = tenta(u)
    res[c["Fantasia"]] = ok
    print("  %-40s %s" % (c["Fantasia"], "ok" if ok else "NULL"))
print("\n== o mesmo nome em lista de 1 com nomes sinteticos ==")
for nome in ("Fornecedor Alfa Ltda", "Sistemas Prime S.A.", "Cloud Nova Ribeiro & Cia", "Conservação Gomes Predial S.A."):
    ok, t = tenta("Item: Notebook corporativo\nLista:\n1 | %s | Vende notebooks e informatica" % nome)
    print("  %-40s %s" % (nome, "ok" if ok else "NULL"))
print("\n== variando o ITEM com lista sintetica fixa ==")
for item in ("Notebook corporativo", "Notebook", "Cadeira de escritorio", "Parafuso", "Licenca de software", "caneta"):
    ok, t = tenta("Item: %s\nLista:\n1 | Fornecedor Alfa Ltda | Vende notebooks e informatica\n2 | Fornecedor Beta Ltda | Vende cadeiras e moveis" % item)
    print("  item=%-28s %s" % (item, "ok" if ok else "NULL"))
