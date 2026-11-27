# -*- coding: utf-8 -*-
import sys, json, time, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import requests
d, f, tok = dd.pull("8451")
H = {"Authorization": tok, "Content-Type": "application/json"}
URL = "https://integrations.desk.ms/v1/deskmanager.ai.prompt"
rows = requests.post("https://api.desk.ms/Clientes/lista", headers=H, json={"Pesquisa": "", "Ativo": "S", "Colunas": {"Fornecedor": "on", "Observacoes": "on"}}, timeout=120).json().get("root", [])
cats = sorted(set(re.search(r"Categoria:\s*([^\n\r]+)", str(r.get("Observacoes", ""))).group(1).strip() for r in rows if re.search(r"Categoria:\s*([^\n\r]+)", str(r.get("Observacoes", "")))))
print("categorias (%d): %s" % (len(cats), cats))


def go(tag, s, u, k=3):
    res = []
    for _ in range(k):
        r = requests.post(URL, headers=H, json={"system": s, "user": u}, timeout=90)
        res.append(r.text[:120].replace("\n", " ") if '"response"' in r.text else "NULL"); time.sleep(0.3)
    print("%-40s %s" % (tag, " || ".join(res)))


for consulta in ("Notebook corporativo HP EliteBook i7 32GB", "Caixas de papelão para expedição", "Helicóptero para resgate"):
    print("\n##", consulta)
    ids = "\n".join("%d | %s" % (i, c) for i, c in enumerate(cats))
    nomes = "\n".join("- " + c for c in cats)
    go("V1 ids + nenhum (atual)", 'Escolha ate 3 categorias da lista que possam fornecer o que a CONSULTA pede. Responda SOMENTE JSON valido em uma linha: {"ids":[numeros],"nenhum":false}. Se nenhuma servir, use "ids":[] e "nenhum":true. SEMPRE responda com o JSON.', "CONSULTA: %s\nCATEGORIAS:\n%s" % (consulta, ids))
    go("V2 nomes das categorias", 'Escolha ate 3 categorias da lista que possam fornecer o que a CONSULTA pede. Responda SOMENTE JSON valido em uma linha: {"categorias":["nome exato"],"nenhum":false}. Se nenhuma servir, use "categorias":[] e "nenhum":true. SEMPRE responda com o JSON.', "CONSULTA: %s\nCATEGORIAS:\n%s" % (consulta, nomes))
    go("V3 melhor categoria (1)", 'Qual das categorias da lista melhor atende a CONSULTA? Responda SOMENTE JSON valido em uma linha: {"categoria":"nome exato ou vazio"}. SEMPRE responda com o JSON.', "CONSULTA: %s\nCATEGORIAS:\n%s" % (consulta, nomes))
    go("V4 texto livre (sem exigir JSON)", "Diga, em uma linha, quais categorias da lista atendem a CONSULTA (cite os nomes exatos).", "CONSULTA: %s\nCATEGORIAS:\n%s" % (consulta, nomes))
