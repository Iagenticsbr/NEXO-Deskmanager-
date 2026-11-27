# -*- coding: utf-8 -*-
"""R26 (SO LEITURA): conta Maestros do ambiente e aplica o MESMO filtro do inventario do Migrador (8923)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb
import builtins
_OUT = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "r26_out_%s.txt" % sys.argv[1]), "w", encoding="utf-8")
def print(*a):
    _OUT.write(" ".join(str(x) for x in a) + "\n"); _OUT.flush()
    builtins.print(*[str(x).encode("ascii", "replace").decode() for x in a])
SELF_NOMES = {"Nexo Manager", "Migrador de Ambiente", "Nexo - Migrador de Ambiente"}
NAO_MIGRAR = {"Nexo - Agente de Gestao"}
A = Amb(sys.argv[1]); A.login()
vistos, totais = {}, []
ords = [[], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}],
        [{"Coluna": "Nome", "Direcao": "true"}], [{"Coluna": "Nome", "Direcao": "false"}]]
for ativo in ("1", ""):
    for o in ords:
        r = A.post("/Maestro/lista", {"Pesquisa": "", "Ativo": ativo, "Ordem": o}, App="Panel", Mobile="false")
        totais.append((ativo, r.get("total")))
        for x in r.get("root") or []:
            x["_ativo_filtro"] = ativo
            vistos.setdefault(str(x.get("Chave")), x)
print("totais informados pela API (Ativo, total):", sorted(set(totais), key=str))
L = sorted(vistos.values(), key=lambda x: int(x["Chave"]))
print("Maestros distintos vistos:", len(L))
for x in L:
    nome = x.get("Nome")
    motivo = "SELF (o proprio Manager)" if nome in SELF_NOMES else ("NAO_MIGRAR (agente)" if nome in NAO_MIGRAR else "")
    print(x["Chave"], "|", nome, "| ativo-filtro:", x["_ativo_filtro"] or "todos", "|", motivo or "migra")
mig = [x for x in L if x.get("Nome") not in SELF_NOMES and x.get("Nome") not in NAO_MIGRAR]
print("Migraveis:", len(mig))
