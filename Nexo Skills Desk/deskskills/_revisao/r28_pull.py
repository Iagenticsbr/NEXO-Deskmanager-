# -*- coding: utf-8 -*-
"""R28 (pesquisa de satisfacao): puxa SO LEITURA os Maestros envolvidos nos 2 ambientes para _revisao/r28/<amb>/.
NEXO (casca), Central de Compradores (backend da casca), Nexo Manager e agente. Nao imprime segredos.
Uso: python r28_pull.py [iagentics|hmg ...]"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb as conectar

AQUI = os.path.dirname(os.path.abspath(__file__))
NOMES = ("NEXO", "Nexo - Central de Compradores", "Nexo Manager", "Nexo - Agente de Gestao")
for amb in (sys.argv[1:] or ["iagentics", "hmg"]):
    A = conectar(amb)
    pasta = os.path.join(AQUI, "r28", amb); os.makedirs(pasta, exist_ok=True)
    ms = A.lista("/Maestro")
    mapa = {}
    for m in ms:
        if m.get("Nome") in NOMES:
            d, f = A.pull(m["Chave"])
            mapa[m["Nome"]] = str(m["Chave"])
            json.dump(d, open(os.path.join(pasta, "maestro-%s.json" % m["Chave"]), "w", encoding="utf-8"), ensure_ascii=False)
            for b in f.get("config") or []:
                if b.get("jsonata"):
                    open(os.path.join(pasta, "%s_%s.txt" % (m["Chave"], b["name"])), "w", encoding="utf-8").write(b["jsonata"])
            print("[%s] %s %s: %d blocos" % (amb, m["Chave"], m["Nome"], len(f.get("config") or [])))
    json.dump(mapa, open(os.path.join(pasta, "mapa.json"), "w", encoding="utf-8"), indent=1)
    print("[%s] mapa:" % amb, mapa, "| total maestros:", len(ms))
