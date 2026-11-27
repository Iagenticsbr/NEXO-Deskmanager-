# -*- coding: utf-8 -*-
"""R17: formato 'nota por fornecedor' (nunca vazio) - confiabilidade com 15/25/40 candidatos, com/sem match."""
import sys, json, time, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
S = ('Voce avalia fornecedores para uma compra. Para CADA fornecedor da lista, de uma nota de 0 a 3 de aderencia ao ITEM, considerando o que ele fornece: '
     '3 = fornece exatamente o item; 2 = fornece algo muito proximo; 1 = relacao fraca; 0 = nao tem relacao. Use somente o que esta escrito na lista. '
     'Responda SOMENTE JSON valido em uma linha, sem markdown: {"notas":[{"id":0,"n":0}]} com todos os ids da lista.')
SCEN = {
    "15 sem nenhum match": ("Notebook corporativo", [(1000 + i, "Fornecedor %d" % i, "Fabrica caixas de papelao" if i % 2 else "Limpeza e conservacao predial") for i in range(15)]),
    "15 com 1 match": ("Notebook corporativo", [(1000 + i, "Fornecedor %d" % i, "Revenda de notebooks e informatica" if i == 9 else "Fabrica caixas de papelao") for i in range(15)]),
    "25 com 3 matches": ("Cadeira de escritorio ergonomica", [(2000 + i, "Fornecedor %d" % i, "Moveis e cadeiras de escritorio" if i in (3, 11, 20) else ("Papelaria" if i % 3 == 0 else "Servicos de TI")) for i in range(25)]),
    "40 sem match": ("Aluguel de projetor", [(3000 + i, "Fornecedor %d" % i, "Parafusos e fixacao industrial") for i in range(40)]),
}
for tag, (item, forn) in SCEN.items():
    u = "ITEM: %s\nLISTA (id | nome | o que fornece):\n%s" % (item, "\n".join("%d | %s | %s" % x for x in forn))
    res = []; ex = ""; validos = 0
    for _ in range(5):
        r = requests.post(URL, headers=H, json={"system": S, "user": u}, timeout=120)
        ok = '"response"' in r.text
        res.append("ok" if ok else "NULL")
        if ok:
            try:
                j = json.loads(json.loads(r.text)["response"])
                notas = {x["id"]: x["n"] for x in j["notas"]}
                validos = len([1 for x in forn if x[0] in notas])
                altos = sorted([k for k, v in notas.items() if v >= 2])
                ex = "cobertura %d/%d | notas>=2: %s" % (validos, len(forn), altos)
            except Exception as e:
                ex = "JSON invalido: %s" % str(e)[:40]
        time.sleep(0.4)
    print("%-22s %s | %s" % (tag, " ".join(res), ex))
