# -*- coding: utf-8 -*-
"""R18: por que o _ia_rank cai no fallback? reproduz o prompt exato do bloco com pools reais e testa variantes."""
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
ti = [c for c in forn if cat(c) in ("TI-HARDWARE", "TI e Tecnologia")][:30]
DESC = {"Alfa": "Revende notebooks, desktops e perifericos de informatica para empresas", "Beta": "Vende papelaria, cadeiras e materiais de escritorio", "Gama": "Monta cenografia, stands e estruturas para eventos corporativos"}


def ia(tag, s, u, k=3):
    res = []
    for _ in range(k):
        r = requests.post(URL, headers=H, json={"system": s, "user": u}, timeout=90)
        res.append(r.text[:90].replace("\n", " ") if '"response"' in r.text else "NULL"); time.sleep(0.3)
    print("%-52s %s" % (tag, " || ".join(res)))


S1 = ('Liste os ids de ate 3 fornecedores da lista que realmente fornecem o que a CONSULTA pede, do mais ao menos adequado. Use o nome, a categoria e o que cada um fornece. '
      'Responda SOMENTE JSON valido em uma linha: {"ids":[numeros],"nenhum":false}. Se nenhum servir, use "ids":[] e "nenhum":true. SEMPRE responda com o JSON.')
linhas_sem = "\n".join("%s | %s | %s | %s" % (c["Chave"], c["Fantasia"][:50], cat(c), "sem descricao") for c in ti)
linhas_com = ("9001 | [TESTE] Alfa Informatica | TI e Tecnologia | %s\n" % DESC["Alfa"]) + linhas_sem
print("pool de %d fornecedores de TI (sem descricao) + 1 descrito" % len(ti))
U = lambda l: "CONSULTA: Notebook corporativo i7 16GB\nFORNECEDORES (id | nome | categoria | o que fornece):\n" + l
ia("A pool 30 sem descricao (nada fornece notebook)", S1, U(linhas_sem))
ia("B pool 31 com 1 descrito (Alfa vende notebook)", S1, U(linhas_com))
S2 = S1.replace(" Se nenhum servir, use \"ids\":[] e \"nenhum\":true. SEMPRE responda com o JSON.", "")
ia("C idem B sem a clausula 'nenhum'", S2, U(linhas_com))
S3 = 'Dos fornecedores da lista, quais vendem o que a CONSULTA pede? Responda SOMENTE JSON valido em uma linha: {"ids":[numeros]}'
ia("D idem B formato simples", S3, U(linhas_com))
pool5 = ("9001 | [TESTE] Alfa Informatica | TI e Tecnologia | %s\n9002 | [TESTE] Beta Papelaria | Administrativo e Escritorio | %s\n9003 | [TESTE] Gama Cenografia | Marketing e Eventos | %s" % (DESC["Alfa"], DESC["Beta"], DESC["Gama"]))
ia("E pool 3 todos descritos (so Alfa serve)", S1, U(pool5))
ia("F pool 3 descritos, formato simples", S3, U(pool5))
ia("G pool 3 descritos, sem exigir JSON", "Dos fornecedores da lista, diga os ids dos que vendem o que a CONSULTA pede, separados por virgula.", U(pool5))
# lista curta: ate 12 candidatos
curta = "\n".join("%s | %s | %s | %s" % (c["Chave"], c["Fantasia"][:40], cat(c), "sem descricao") for c in ti[:10])
ia("H pool 10 sem descricao + Alfa", S1, U("9001 | [TESTE] Alfa Informatica | TI e Tecnologia | %s\n%s" % (DESC["Alfa"], curta)))
ia("I pool 10 sem descricao + Alfa (simples)", S3, U("9001 | [TESTE] Alfa Informatica | TI e Tecnologia | %s\n%s" % (DESC["Alfa"], curta)))
