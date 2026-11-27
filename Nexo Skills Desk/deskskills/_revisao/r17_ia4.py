# -*- coding: utf-8 -*-
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
S = 'Voce e um assistente de compras. Escolha ate 3 fornecedores da lista que atendem ao item. Responda SOMENTE JSON: {"sugestoes":[{"chave":0,"motivo":""}]}'
forn = [(1000 + i, "Fornecedor %d Ltda" % i, "Revende notebooks, desktops e perifericos de informatica" if i % 3 == 0 else "Presta servicos de limpeza e conservacao predial") for i in range(15)]
V = {
    "dict-lista (formato atual)": json.dumps({"item": "Notebook corporativo", "fornecedores": [{"chave": c, "nome": n, "observacoes": o} for c, n, o in forn]}, ensure_ascii=False),
    "lista de strings": json.dumps({"item": "Notebook corporativo", "fornecedores": ["%d | %s | %s" % x for x in forn]}, ensure_ascii=False),
    "texto puro": "Item: Notebook corporativo\nFornecedores:\n" + "\n".join("%d | %s | %s" % x for x in forn),
    "texto puro, 40 fornecedores": "Item: Notebook corporativo\nFornecedores:\n" + "\n".join("%d | Fornecedor %d Ltda | %s" % (2000 + i, i, "Revende notebooks e informatica" if i % 5 == 0 else "Servicos de limpeza predial e conservacao") for i in range(40)),
    "texto puro, 120 fornecedores": "Item: Notebook corporativo\nFornecedores:\n" + "\n".join("%d | Fornecedor %d Ltda | %s" % (3000 + i, i, "Revende notebooks e informatica" if i % 17 == 0 else "Servicos de limpeza predial e conservacao") for i in range(120)),
}
for tag, u in V.items():
    res = []
    for _ in range(4):
        r = requests.post(URL, headers=H, json={"system": S, "user": u}, timeout=120)
        txt = r.text
        res.append("ok" if '"response"' in txt else "NULL")
        last = txt
        time.sleep(0.4)
    print("%-32s len(user)=%-5d %s | %s" % (tag, len(u), " ".join(res), last[:150].replace("\n", " ")))
