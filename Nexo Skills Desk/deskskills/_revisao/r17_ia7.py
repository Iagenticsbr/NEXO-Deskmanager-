# -*- coding: utf-8 -*-
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
S = 'Responda SOMENTE JSON: {"resposta":"..."}'
U = "Item: Notebook\nFornecedores:\n" + "\n".join("%d | Fornecedor %d Ltda | Revende notebooks e informatica" % (1000 + i, i) for i in range(5))
print("== mesmo prompt, espacando as chamadas ==")
for pausa in (0.2, 3, 8):
    res = []
    for _ in range(4):
        r = requests.post(URL, headers=H, json={"system": S, "user": U}, timeout=120)
        res.append("ok" if '"response"' in r.text else "NULL"); time.sleep(pausa)
    print("pausa %ss: %s" % (pausa, " ".join(res)))
print("\n== variando o 'system' (mesmo user) ==")
for tag, s in (("JSON simples", S), ("sem exigir JSON", "Responda em uma frase."), ("pede lista JSON", 'Responda SOMENTE JSON: {"fornecedores":["nome"]}')):
    res = []
    for _ in range(3):
        r = requests.post(URL, headers=H, json={"system": s, "user": U}, timeout=120)
        res.append("ok" if '"response"' in r.text else "NULL"); time.sleep(3)
    print("%-20s %s" % (tag, " ".join(res)))
r = requests.post(URL, headers=H, json={"system": "Responda em uma frase.", "user": U}, timeout=120)
print("\nexemplo de resposta ok:", r.text[:240].replace("\n", " "))
