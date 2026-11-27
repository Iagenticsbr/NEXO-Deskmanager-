# -*- coding: utf-8 -*-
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
def linhas(n):
    return "\n".join("%s | %s | Vende %s" % (c["Chave"], c["Fantasia"], "notebooks e informatica" if i % 4 == 0 else "limpeza e conservacao predial") for i, c in enumerate(forn[:n]))
for n in (3, 8, 15, 25, 40):
    res = []
    for _ in range(8):
        r = requests.post(URL, headers=H, json={"system": S, "user": "Item: Notebook corporativo\nLista:\n" + linhas(n)}, timeout=120)
        res.append("ok" if '"response"' in r.text else "NULL"); time.sleep(0.8)
    print("candidatos=%-3d %s" % (n, " ".join(res)))
