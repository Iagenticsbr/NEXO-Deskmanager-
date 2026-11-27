# -*- coding: utf-8 -*-
import sys, json, time, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
rows = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on"}}, timeout=120).json().get("root", [])
forn = [c for c in rows if str(c.get("Fornecedor", "")).upper() == "S"]
def linhas(n):
    return "\n".join("%s | %s | Vende %s" % (c["Chave"], c["Fantasia"], "notebooks e informatica" if i % 4 == 0 else "limpeza e conservacao predial") for i, c in enumerate(forn[:n]))
def go(tag, s, u):
    r = requests.post(URL, headers=H, json={"system": s, "user": u}, timeout=120)
    print("%-46s %s" % (tag, r.text[:260].replace("\n", " ")))
U15 = "Item: Notebook corporativo\nLista:\n" + linhas(15)
U3 = "Item: Notebook corporativo\nLista:\n" + linhas(3)
go("n=15 texto livre", "Escolha ate 3 fornecedores da lista que vendem o item.", U15)
go("n=3  texto livre", "Escolha ate 3 fornecedores da lista que vendem o item.", U3)
go("n=15 JSON + campo 'obs' livre", 'Escolha ate 3 fornecedores da lista que vendem o item. Responda SOMENTE JSON valido: {"ids":[numeros],"obs":"texto curto"}', U15)
go("n=3  JSON + campo 'obs' livre", 'Escolha ate 3 fornecedores da lista que vendem o item. Responda SOMENTE JSON valido: {"ids":[numeros],"obs":"texto curto"}', U3)
go("n=15 JSON ids (so inteiros) 'se nenhum, []'", 'Escolha ate 3 fornecedores da lista que vendem o item. Se nenhum vender, use lista vazia. Responda SOMENTE JSON valido: {"ids":[numeros]}', U15)
go("n=15 ids, ordem user antes", 'Responda SOMENTE JSON valido: {"ids":[numeros]}. Escolha ate 3 ids da lista que vendem o item.', U15)
go("n=15 chaves como strings 'A1..'", 'Escolha ate 3 fornecedores da lista que vendem o item. Responda SOMENTE JSON valido: {"ids":["codigo"]}', U15.replace("\n10", "\nF10"))
