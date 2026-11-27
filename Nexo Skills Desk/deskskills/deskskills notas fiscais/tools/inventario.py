# -*- coding: utf-8 -*-
"""Inventario SOMENTE LEITURA do ambiente (Maestros, Tables, Embeds, Crons, perfis, operadores)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, RAIZ

A = Amb()
A.login()
print("prefixo:", A.prefixo)
ms = A.lista("/Maestro")
print("\nMAESTROS (%d):" % len(ms))
for m in sorted(ms, key=lambda x: int(x["Chave"])):
    print("  %s | %s" % (m["Chave"], m.get("Nome")))
ts = A.lista("/TablesCMaestro", "Titulo")
print("\nTABLES (%d):" % len(ts))
for t in sorted(ts, key=lambda x: int(x["Chave"])):
    print("  %s | %s" % (t["Chave"], t.get("Titulo")))
es = A.lista("/EmbedMaestro", "Titulo")
print("\nEMBEDS (%d):" % len(es))
for e in es:
    print("  %s | %s | oper=%s | portal=%s | aba=%s | maestro=%s" % (e["Chave"], e.get("Titulo"), e.get("NomeMenuOper"), e.get("NomeMenuPortal"), e.get("NomeAbaOper"), e.get("Maestro")))
cs = A.lista("/CronMaestro")
print("\nCRONS (%d):" % len(cs))
for c in cs:
    print("  %s | %s | tipo=%s | prox=%s" % (c["Chave"], c.get("Nome"), c.get("Tipo"), c.get("ProximoEnvio")))
pf = A.post("/PerfilOperador/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": [], "Ajax": "true"}, Menu="Maestro", Modal="Maestro", App="Panel")
print("\nPERFIS:", [(x.get("id"), x.get("text")) for x in pf.get("root") or []])
json.dump({"maestros": ms, "tables": ts, "embeds": es, "crons": cs, "perfis": pf.get("root")},
          open(os.path.join(RAIZ, "inventario_ambiente.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
