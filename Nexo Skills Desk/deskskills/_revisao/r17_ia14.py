# -*- coding: utf-8 -*-
"""R17: a IA devolve null quando NADA casa? Testa instrucoes explicitas para o caso 'nenhum'."""
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"


def go(tag, s, u, k=3):
    res = []
    for _ in range(k):
        r = requests.post(URL, headers=H, json={"system": s, "user": u}, timeout=90)
        res.append(r.text[:75].replace("\n", " ") if '"response"' in r.text else "NULL"); time.sleep(0.4)
    print("%-44s %s" % (tag, " || ".join(res)))


U0 = "Item: Notebook corporativo\nLista:\n1029 | Embalagens Premium EIRELI | Fabrica caixas de papelao e embalagens\n1028 | Martins Engenharia ME | Obras e projetos de engenharia"
S_A = 'Escolha ate 3 fornecedores da lista que vendem o item. Responda SOMENTE JSON valido em uma linha: {"ids":[numeros]}'
S_B = S_A + ' Se NENHUM fornecedor da lista vender o item, responda exatamente {"ids":[]} (nunca deixe a resposta vazia).'
S_C = 'Voce classifica fornecedores. Para cada fornecedor da lista diga se atende ao item. Responda SOMENTE JSON valido em uma linha: {"avaliacao":[{"id":0,"atende":true}]}'
S_D = 'Responda SOMENTE JSON valido em uma linha: {"ids":[numeros],"nenhum":false}. Liste os ids da lista que vendem o item; se nenhum vender, use "ids":[] e "nenhum":true. SEMPRE responda com o JSON.'
go("A sem instrucao p/ vazio (atual)", S_A, U0)
go("B 'responda exatamente {ids:[]}'", S_B, U0)
go("C avaliacao por fornecedor (atende true/false)", S_C, U0)
go("D ids + flag nenhum", S_D, U0)
UL = "Item: Notebook corporativo\nLista:\n" + "\n".join("%d | Fornecedor %d | %s" % (1000 + i, i, "Fabrica caixas de papelao" if i % 2 else "Limpeza predial") for i in range(15))
go("B com 15 sem match", S_B, UL)
go("D com 15 sem match", S_D, UL)
UM = "Item: Notebook corporativo\nLista:\n" + "\n".join("%d | Fornecedor %d | %s" % (1000 + i, i, "Revenda de notebooks e informatica" if i == 9 else "Fabrica caixas de papelao") for i in range(15))
go("B com 15 e 1 match", S_B, UM)
go("D com 15 e 1 match", S_D, UM)
go("mercado: 1 fornecedor tipico p/ item (sem lista)", 'Responda SOMENTE JSON valido em uma linha: {"mercado":[{"nome":"","motivo":"ate 8 palavras"}]}. Cite ate 2 empresas conhecidas no Brasil que fornecem o item.', "Item: Notebook corporativo")
