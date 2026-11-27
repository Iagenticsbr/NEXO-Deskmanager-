# -*- coding: utf-8 -*-
"""R34 (SO LEITURA): investiga como /Maestro/lista trata pastas (CodDir/Pasta). Nao grava nada."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb

A = amb(sys.argv[1] if len(sys.argv) > 1 else "iagentics")

def resumo(r):
    root = r.get("root") or []
    return {"total": r.get("total"), "n": len(root), "outras_chaves": [k for k in r.keys() if k != "root"],
            "itens": [(x.get("Chave"), x.get("Nome"), x.get("Pasta"), x.get("CodDir")) for x in root]}

base = {"Pesquisa": "", "Ativo": "1", "Ordem": []}
r = A.post("/Maestro/lista", base, App="Panel", Mobile="false")
print("PADRAO:", json.dumps(resumo(r), ensure_ascii=True)[:3000])
print("RODAPE:", str(r.get("rodape"))[:300])

for extra in ({"CodDir": "0"}, {"CodDir": ""}, {"Pasta": "S"}, {"CodDir": "-1"}, {"TodasPastas": "S"}):
    d = dict(base); d.update(extra)
    try:
        r2 = A.post("/Maestro/lista", d, App="Panel", Mobile="false")
        print("DADOS+", extra, "->", json.dumps(resumo(r2), ensure_ascii=True)[:1500])
    except Exception as e:
        print("DADOS+", extra, "ERRO", e)
    try:
        r3 = A.post("/Maestro/lista", base, App="Panel", Mobile="false", **{k: v for k, v in extra.items()})
        print("FORM+", extra, "->", json.dumps(resumo(r3), ensure_ascii=True)[:1500])
    except Exception as e:
        print("FORM+", extra, "ERRO", e)

# Maestros conhecidos que nao apareceram: ainda existem?
for k in (8923, 8936, 8950, 9038, 9052):
    try:
        d = A.post("/Maestro", {"Chave": str(k)}, Origem="Construtor", App="Ticket")
        tm = d.get("TMaestro") or {}
        print("DETALHE", k, tm.get("Nome"), "Ativo=", tm.get("Ativo"), "| chaves topo:", [x for x in d.keys() if x != "TMaestro"],
              "| dir:", {x: tm.get(x) for x in tm if "dir" in x.lower() or "pasta" in x.lower()})
    except Exception as e:
        print("DETALHE", k, "ERRO", str(e)[:200])
