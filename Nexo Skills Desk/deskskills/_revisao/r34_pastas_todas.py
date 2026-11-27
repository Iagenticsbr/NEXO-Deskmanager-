# -*- coding: utf-8 -*-
"""R34 (SO LEITURA): junta TODOS os Maestros (ordenacoes + pesquisa por letra/prefixo) e mostra Pasta/CodDir de cada um.
Uso: python r34_pastas_todas.py <amb>. Nao grava nada."""
import sys, os, json, string
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb

A = amb(sys.argv[1] if len(sys.argv) > 1 else "iagentics")
v = {}
def junta(pesq, o):
    r = A.post("/Maestro/lista", {"Pesquisa": pesq, "Ativo": "", "Ordem": o}, App="Panel", Mobile="false")
    for x in r.get("root") or []:
        v[str(x.get("Chave"))] = x
    return r.get("total")
ords = ([], [{"Coluna": "Chave", "Direcao": "true"}], [{"Coluna": "Chave", "Direcao": "false"}],
        [{"Coluna": "Nome", "Direcao": "true"}], [{"Coluna": "Nome", "Direcao": "false"}])
total = junta("", [])
for o in ords:
    junta("", o)
for termo in ["Nexo", "NexoSpend", "Agente", "Manager", "GA", "VOT", "DeskMail", "RFQ", "RC", "Spend"] + list(string.ascii_uppercase) + list("0123456789"):
    if len(v) >= (total or 0):
        break
    for o in ords[1:3]:
        junta(termo, o)
print("total informado:", total, "| alcancados:", len(v))
for k in sorted(v, key=int):
    x = v[k]
    print(k, "|", x.get("Nome"), "| Pasta=%r CodDir=%r" % (x.get("Pasta"), x.get("CodDir")))
com_pasta = [k for k in v if str(v[k].get("CodDir") or "0") not in ("0", "") or v[k].get("Pasta")]
print("Maestros em pasta (CodDir != 0 ou Pasta preenchida):", com_pasta)
