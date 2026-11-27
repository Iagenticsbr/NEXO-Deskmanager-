# -*- coding: utf-8 -*-
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
J = 'Responda SOMENTE JSON: {"resposta":"..."}'
CASOS = {
    "A simples": ("Voce e um assistente de compras. " + J, '{"item":"Notebook"}'),
    "B 1 fornecedor (lista de dict)": ("Voce e um assistente de compras. " + J, json.dumps({"item": "Notebook", "fornecedores": [{"nome": "Sistemas Prime", "obs": "TI"}]})),
    "F lista de strings": ("Voce e a MIA. " + J, json.dumps({"pergunta": "quais fornecedores de TI?", "contexto": {"fornecedores": ["Sistemas Prime", "Cloud Nova"]}}, ensure_ascii=False)),
    "I 15 fornecedores": ("Voce e um assistente de compras. " + J, json.dumps({"item": "Notebook", "fornecedores": [{"chave": i, "nome": "Forn %d" % i, "observacoes": "Categoria: TI"} for i in range(15)]})),
}
for tag, (s, u) in CASOS.items():
    res = []
    for _ in range(5):
        r = requests.post(URL, headers=H, json={"system": s, "user": u}, timeout=120)
        res.append("ok" if r.text.strip() not in ("null", "") and '"response"' in r.text else "NULL")
        time.sleep(0.5)
    print("%-34s %s" % (tag, " ".join(res)))
