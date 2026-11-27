# -*- coding: utf-8 -*-
import sys, json, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
S = ('Liste ate 8 palavras-chave (sinonimos, termos relacionados e ramo de atividade de quem fornece) para encontrar fornecedores do que a CONSULTA pede, '
     'em portugues, sem acentos, em minusculas. Responda SOMENTE JSON valido em uma linha: {"palavras":["..."]}')
for c in ("Notebook corporativo HP EliteBook i7 32GB", "Locação de equipamento audiovisual - projetor", "Caixas de papelão para expedição", "Cadeira ergonômica de escritório", "Licença de software de design", "Serviço de limpeza predial", "Helicóptero para resgate"):
    res = []
    for _ in range(3):
        r = requests.post(URL, headers=H, json={"system": S, "user": "CONSULTA: " + c}, timeout=60)
        res.append(json.loads(json.loads(r.text)["response"]).get("palavras") if '"response"' in r.text else "NULL"); time.sleep(0.3)
    print("%-48s %s" % (c[:48], res[0] if res[0] != "NULL" else res))
