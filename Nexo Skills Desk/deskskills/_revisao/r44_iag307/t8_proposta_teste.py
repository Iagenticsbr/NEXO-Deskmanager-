# -*- coding: utf-8 -*-
"""Cria uma proposta de TESTE numa RFQ do hmg pelo fluxo real (sem gravar Tables direto):
1) Sourcing (8536) "Convidar Fornecedor" com fornecedor [TESTE] e e-mail @teste.local (nao recebe e-mail);
2) le o token do convite na T6 (rota singular);
3) Portal do Fornecedor (8537) "enviar_proposta" com esse token.
Uso: python t8_proposta_teste.py <RFQ> [--nome "..."] [--preco 4500] [--prazo 10]"""
import json, sys, time
import requests
from _nx import Nexo


def arg(nome, padrao):
    return sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv else padrao


N = Nexo("hmg")
rfq = sys.argv[1]
nome = arg("--nome", "[TESTE] Fornecedor Alfa IAG-307")
email = arg("--email", "fornecedor.alfa.iag307@teste.local")
preco = arg("--preco", "4500.00")
prazo = arg("--prazo", "10")
m = N.sign(N.master, "Master")


def dossie():
    d = N.call("rfq", {"acao": "Dossie", "chaveRFQ": rfq, "ctx": m})
    assert d.get("ok") == "S", d.get("erro")
    return json.loads(d["dossie_json"])


D = dossie()
q = D["rfq"]
print("RFQ", q["rfq"], "|", q["item"], "| status", q["status"], "| propostas antes:", len(D["propostas"]))
assert not str(q["status"]).lower().startswith("cotacao aprovada"), "cotacao encerrada: o portal recusa propostas"

conv = next((c for c in D["fornecedores"] if str(c.get("email", "")).lower() == email), None)
if not conv:
    url51 = str(N.A.pull("8536")[0]["TMaestro"]["Token"]).replace("&get=true", "")
    r = requests.post(url51, json={"acao": "Convidar Fornecedor", "tipo": "mercado", "chave_cliente": "", "nome": nome, "email": email,
                                   "motivo": "Fornecedor de teste para validar o parecer tecnico (IAG-307)",
                                   "descricao": "Fornecedor ficticio de teste que cota notebooks e equipamentos de informatica",
                                   "chaveRFQ": q["rfq"], "chaveRC": q["rc"], "item": q["item"], "qtd": q["qtd"], "template": ""}, timeout=170)
    print("  convite: HTTP", r.status_code, "|", r.text[:160].replace("\n", " "))
    for _ in range(6):
        time.sleep(3)
        D = dossie()
        conv = next((c for c in D["fornecedores"] if str(c.get("email", "")).lower() == email), None)
        if conv:
            break
assert conv, "convite nao registrado na T6"
t6 = N.um(6, conv["chave"])
tok = str(t6.get("Campo35") or "")
assert tok, "convite sem token"
print("  convite registrado: T6", conv["chave"], "|", conv["nome"], "|", conv["status"])

url37 = str(N.A.pull("8537")[0]["TMaestro"]["Token"]).replace("&get=true", "")
r = requests.post(url37, json={"acao": "enviar_proposta", "t": tok, "preco": preco, "prazo": prazo, "condicao": "28 dias",
                               "obs": "[TESTE] Proposta ficticia para testar o parecer tecnico do requisitante (IAG-307).",
                               "moeda": "BRL", "unidade": "UN"}, timeout=170)
j = r.json() if r.text.strip().startswith("{") else {"raw": r.text[:200]}
print("  portal enviar_proposta:", j)
assert j.get("ok") == "S", j
D = dossie()
p = [x for x in D["propostas"] if x.get("chave_fornecedor") == conv["chave"] or x.get("fornecedor") == nome]
print("propostas agora:", [{"chave": x["chave"], "fornecedor": x["fornecedor"], "preco": x["preco"], "prazo": x["prazo"], "status": x["status"]} for x in D["propostas"]])
assert p, "proposta nao apareceu no dossie"
print("OK: proposta de teste", p[0]["chave"], "na", rfq)
