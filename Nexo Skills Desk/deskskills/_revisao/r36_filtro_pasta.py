# -*- coding: utf-8 -*-
"""R36 (SO LEITURA): /Maestro/lista filtra por pasta (CodDir)? E o que /Maestro/listapastas devolve."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb
A = amb("iagentics")
c, t = A.raw("POST", "/Maestro/listapastas", {"Dados": json.dumps({"Arvore": "true"}), "App": "Panel"})
arv = json.loads(t); print("ARVORE:", json.dumps(arv, ensure_ascii=False)[:900])
c, t = A.raw("POST", "/Maestro/listapastas", {"Dados": json.dumps({"CodDir": 5}), "App": "Panel"})
print("LISTAPASTAS CodDir=5:", t[:700])
cod = [p["Chave"] for p in arv.get("root") or [] if p.get("Nome") == "Nexo Compras"][0]
for o in ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}]):
    for ativo in ("1", ""):
        r = A.post("/Maestro/lista", {"Pesquisa": "", "Ativo": ativo, "Ordem": o, "CodDir": cod}, App="Panel", Mobile="false")
        print("lista CodDir=%s Ativo=%r ordem=%s -> total %s n %d %s" % (cod, ativo, o[:1] and o[0]["Direcao"], r.get("total"), len(r.get("root") or []),
              sorted(x["Chave"] for x in r.get("root") or [])))
r = A.post("/Maestro/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": [], "CodDir": 0}, App="Panel", Mobile="false")
print("lista CodDir=0 (raiz) -> total", r.get("total"))
r = A.post("/Maestro/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": []}, App="Panel", Mobile="false")
print("lista sem CodDir -> total", r.get("total"))
