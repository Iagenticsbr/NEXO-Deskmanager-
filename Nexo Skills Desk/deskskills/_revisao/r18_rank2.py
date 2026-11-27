# -*- coding: utf-8 -*-
import sys, json, time, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
rows = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Chave": "on", "Fornecedor": "on", "Fantasia": "on", "Observacoes": "on"}}, timeout=120).json().get("root", [])
forn = [c for c in rows if str(c.get("Fornecedor", "")).upper() == "S"]
def cat(c):
    m = re.search(r"Categoria:\s*([^\n\r]+)", str(c.get("Observacoes", "")))
    return m.group(1).strip() if m else "-"
D = {"TI e Tecnologia": "Desenvolve sistemas, vende licencas de software e presta servicos de TI e nuvem", "TI-HARDWARE": "Revende notebooks, servidores, monitores e equipamentos de informatica",
     "LOG-EMBALAGEM": "Fabrica caixas de papelao e embalagens para transporte", "MRO-FIXACAO": "Vende parafusos, porcas e itens de fixacao industrial", "Marketing e Eventos": "Organiza eventos e monta cenografia",
     "Facilities e Infraestrutura": "Presta servicos de limpeza e conservacao predial", "Administrativo e Escritorio": "Vende papelaria, cadeiras e materiais de escritorio", "Compras - Material - Brinde/Doação": "Produz brindes personalizados"}
S3 = 'Dos fornecedores da lista, quais vendem o que a CONSULTA pede? Responda SOMENTE JSON valido em uma linha: {"ids":[numeros]}'
S1 = ('Liste os ids de ate 3 fornecedores da lista que realmente fornecem o que a CONSULTA pede. '
      'Responda SOMENTE JSON valido em uma linha: {"ids":[numeros],"nenhum":false}. Se nenhum servir, use "ids":[] e "nenhum":true. SEMPRE responda com o JSON.')
import random
random.seed(7)
for n in (10, 20, 30):
    pool = random.sample(forn, n)
    linhas = "\n".join("%s | %s | %s | %s" % (c["Chave"], c["Fantasia"][:40], cat(c), D.get(cat(c), "Fornecedor diversos")) for c in pool)
    tem_ti = any(cat(c) in ("TI-HARDWARE",) for c in pool)
    for consulta in ("Notebook corporativo i7 16GB", "Parafusos de aco inox"):
        u = "CONSULTA: %s\nFORNECEDORES (id | nome | categoria | o que fornece):\n%s" % (consulta, linhas)
        for tag, s in (("S3 simples", S3), ("S1 com nenhum", S1)):
            res = []
            for _ in range(3):
                r = requests.post(URL, headers=H, json={"system": s, "user": u}, timeout=90)
                res.append(("ok" if '"response"' in r.text else "NULL")); time.sleep(0.3)
            print("pool=%-2d %-30s %-14s %s" % (n, consulta[:30], tag, " ".join(res)))
