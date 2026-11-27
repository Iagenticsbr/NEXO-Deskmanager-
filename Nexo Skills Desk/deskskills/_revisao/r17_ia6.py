# -*- coding: utf-8 -*-
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
S = 'Responda SOMENTE JSON: {"resposta":"..."}'


def n(tag, u, k=3):
    res = []
    for _ in range(k):
        r = requests.post(URL, headers=H, json={"system": S, "user": u}, timeout=120)
        res.append("ok" if '"response"' in r.text else "NULL"); time.sleep(0.3)
    print("%-52s %s" % (tag, " ".join(res)))


nomes = ["Sistemas Prime", "Cloud Nova", "Gomes Papeis", "Martins Ferramentas", "Embalagens Premium"]
n("v0 so nomes (controle)", "Item: Notebook\nFornecedores: " + "; ".join(nomes))
n("v1 nome: descricao (sem numero/pipe)", "Item: Notebook\n" + "\n".join("%s: revende notebooks e informatica" % x for x in nomes))
n("v2 pipes, sem numeros", "Item: Notebook\n" + "\n".join("%s | revende notebooks e informatica" % x for x in nomes))
n("v3 numeros, sem pipe", "Item: Notebook\n" + "\n".join("%d %s" % (1000 + i, x) for i, x in enumerate(nomes)))
n("v4 com Ltda", "Item: Notebook\nFornecedores: " + "; ".join(x + " Ltda" for x in nomes))
n("v5 descricao sem a palavra revende", "Item: Notebook\n" + "\n".join("%s: vende computadores e perifericos" % x for x in nomes))
n("v6 json lista de objetos com 2 chaves", json.dumps({"item": "Notebook", "fornecedores": [{"nome": x, "ramo": "informatica"} for x in nomes]}, ensure_ascii=False))
n("v7 'Fornecedor 0 Ltda' x5", "Item: Notebook\n" + "\n".join("Fornecedor %d Ltda" % i for i in range(5)))
n("v8 nomes do cadastro real x15", "Item: Notebook\nFornecedores: " + "; ".join(["Embalagens Premium EIRELI", "Martins Engenharia ME", "Conservação Gomes Predial S.A.", "Carvalho Fixa S.A.", "Sistemas Prime S.A.", "Escritório Central EPP", "Comunicação Pereira Mais & Cia", "Martins Ferramentas EIRELI", "Cloud Nova Ribeiro & Cia", "Caixas Industrial Ltda", "Eletrônicos Rocha Brasil & Cia", "Gomes Papéis & Cia", "Marketing Almeida Studio EPP", "Promocional Top Mendes Ltda", "Personalizados Lima Premium S.A."]))
