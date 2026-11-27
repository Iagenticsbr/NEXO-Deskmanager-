# -*- coding: utf-8 -*-
"""Carrega a arvore de categorias v1 na Table 'NexoSpend NF - Categorias' (so cria o que falta; nao apaga)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, RAIZ, ESTADO, carregar
st = carregar(ESTADO)
t = st["tables"]["categorias"]; C = t["cols"]
A = Amb(); A.login()
arv = json.load(open(os.path.join(RAIZ, "tables", "categorias_v1.json"), encoding="utf-8"))["categorias"]
ex = {(r.get(C["categoria"]), r.get(C["subcategoria"])) for r in A.rows(t["tid"])}
n = 0
for c in arv:
    for s in c["subs"]:
        if (c["categoria"], s["sub"]) in ex:
            continue
        row = {"Chave": "", C["categoria"]: c["categoria"], C["subcategoria"]: s["sub"], C["descricao"]: s["desc"], C["exemplos"]: s["ex"],
               C["ncm_prefixos"]: s["ncm"], C["servico_codigos"]: s["serv"], C["cnae_prefixos"]: s["cnae"], C["natureza"]: c["natureza"],
               C["ativa"]: "S", C["palavras"]: s["pal"]}
        c_, txt = A.put_row(t["tid"], row)
        assert c_ == 200 and txt.strip('"').isdigit(), txt[:100]
        n += 1
print("criadas:", n, "| total na Table:", len(A.rows(t["tid"])))
