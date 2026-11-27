# -*- coding: utf-8 -*-
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
S = 'Escolha ate 3 fornecedores da lista que vendem o item. Responda SOMENTE JSON valido em uma linha, sem markdown: {"ids":[numeros]}'


def go(tag, u, s=S, k=2):
    res = []
    for _ in range(k):
        r = requests.post(URL, headers=H, json={"system": s, "user": u}, timeout=90)
        res.append(r.text[:70].replace("\n", " ") if '"response"' in r.text else "NULL"); time.sleep(0.5)
    print("%-52s %s" % (tag, " || ".join(res)))


base = "Item: Notebook corporativo\nLista:\n%s | %s | %s"
go("P0 original (1029|Embalagens Premium|Vende notebooks)", base % (1029, "Embalagens Premium EIRELI", "Vende notebooks e informatica"))
go("P1 id=1", base % (1, "Embalagens Premium EIRELI", "Vende notebooks e informatica"))
go("P2 sem descricao", "Item: Notebook corporativo\nLista:\n1029 | Embalagens Premium EIRELI")
go("P3 nome trocado", base % (1029, "Alfa Tecnologia Ltda", "Vende notebooks e informatica"))
go("P4 descricao coerente com o nome", base % (1029, "Embalagens Premium EIRELI", "Fabrica caixas de papelao e embalagens"))
go("P5 item coerente com o nome", "Item: Caixas de papelao\nLista:\n1029 | Embalagens Premium EIRELI | Fabrica caixas de papelao e embalagens")
go("P6 coerente, 2 fornecedores", "Item: Notebook corporativo\nLista:\n1 | Alfa Tecnologia Ltda | Vende notebooks e informatica\n2 | Embalagens Premium EIRELI | Fabrica caixas de papelao")
go("P7 contraditorio (pacote que 'vende notebooks')", base % (7, "Pacote Total Ltda", "Vende notebooks"))
go("P8 texto livre p/ P0", base % (1029, "Embalagens Premium EIRELI", "Vende notebooks e informatica"), "Escolha ate 3 fornecedores da lista que vendem o item.")
