# -*- coding: utf-8 -*-
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"


def n(tag, s, u, k=3):
    res = []
    for _ in range(k):
        r = requests.post(URL, headers=H, json={"system": s, "user": u}, timeout=120)
        res.append("ok" if '"response"' in r.text else "NULL"); time.sleep(0.3)
    print("%-62s %s" % (tag, " ".join(res)))


forn = "\n".join("%d | Fornecedor %d Ltda | Revende notebooks e informatica" % (1000 + i, i) for i in range(5))
n("controle A (simples)", 'Responda SOMENTE JSON: {"resposta":"..."}', '{"item":"Notebook"}')
n("1 sistema curto + 5 fornecedores texto (saida: resposta)", 'Responda SOMENTE JSON: {"resposta":"..."}', "Item: Notebook\nFornecedores:\n" + forn)
n("saida pede 'sugestoes' com chave numerica", 'Escolha fornecedores. Responda SOMENTE JSON: {"sugestoes":[{"chave":0,"motivo":""}]}', "Item: Notebook\nFornecedores:\n" + forn)
n("saida pede 'sugestoes' com nome", 'Escolha fornecedores. Responda SOMENTE JSON: {"sugestoes":[{"nome":"","motivo":""}]}', "Item: Notebook\nFornecedores:\n" + forn)
n("sem exigir JSON (texto livre)", "Escolha ate 3 fornecedores da lista que atendem ao item e explique em 1 linha cada.", "Item: Notebook\nFornecedores:\n" + forn)
n("5 fornecedores, lista curta de nomes", 'Responda SOMENTE JSON: {"resposta":"..."}', "Item: Notebook\nFornecedores: Sistemas Prime; Cloud Nova; Gomes Papeis; Martins Ferramentas; Embalagens Premium")
n("mesma lista mas pergunta de outro assunto", 'Responda SOMENTE JSON: {"resposta":"..."}', "Quantos fornecedores ha na lista?\n" + forn)
n("system com a palavra 'homologado'", 'Voce escolhe fornecedores homologados. Responda SOMENTE JSON: {"resposta":"..."}', "Item: Notebook\nFornecedores:\n" + forn)
