# -*- coding: utf-8 -*-
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"


def ia(system, user, tag):
    t0 = time.time()
    r = requests.post(URL, headers=H, json={"system": system, "user": user}, timeout=120)
    print("[%-44s] %.1fs -> %s" % (tag, time.time() - t0, r.text[:170].replace("\n", " ")))


J = 'Responda SOMENTE JSON: {"resposta":"..."}'
ia("Voce e um assistente de compras. " + J, '{"item":"Notebook"}', "A item simples")
ia("Voce e um assistente de compras. " + J, json.dumps({"item": "Notebook", "fornecedores": [{"nome": "Sistemas Prime", "obs": "TI"}]}), "B lista de fornecedores sem email")
ia("Voce e um assistente de compras. " + J, json.dumps({"item": "Notebook", "fornecedores": [{"nome": "Sistemas Prime", "email": "x@x.com"}]}), "C com campo email")
ia("Voce e o Agente de Sourcing de Fornecedores da integracao IAgentics + Desk Manager. " + J, '{"item":"Notebook"}', "D nome 'Agente de Sourcing...'")
ia("Sugira fornecedores. Responda SOMENTE JSON: {\"sugestoes\":[{\"nome\":\"\"}]}", '{"item":"Notebook"}', "E chave 'sugestoes'")
ia("Voce e a MIA. Responda SOMENTE JSON: {\"resposta\":\"...\"}", json.dumps({"pergunta": "quais fornecedores de TI?", "contexto": {"fornecedores": ["Sistemas Prime", "Cloud Nova"]}}), "F MIA com lista")
ia("Responda SOMENTE JSON: {\"resposta\":\"...\"}", json.dumps({"x": "a" * 3000}), "G user grande 3KB")
ia("Voce e um assistente. " + "Instrucao longa. " * 80 + J, '{"item":"x"}', "H system longo")
ia("Voce e um assistente de compras. " + J, json.dumps({"item": "Notebook", "fornecedores": [{"chave": i, "nome": "Forn %d" % i, "observacoes": "Categoria: TI"} for i in range(15)]}), "I 15 fornecedores com observacoes")
ia("Voce e um assistente de compras. " + J, json.dumps({"item": "Notebook", "fornecedores": [{"chave": i, "nome": "Forn %d" % i, "observacoes": "Revende notebooks, desktops e perifericos de informatica"} for i in range(15)]}), "J 15 com descricao")
