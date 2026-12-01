# -*- coding: utf-8 -*-
"""Task 1b: puxa o codigo vivo dos Maestros do hmg para out/live/<chave>/ (so leitura).
Uso: python t1_pull.py [chave ...]   (padrao: 8545 Central, 8533 NEXO, 8531 RFQ Agent, 8538 Operacoes)"""
import json, os, sys
from _env import Amb, OUT
A = Amb("hmg")
chaves = sys.argv[1:] or ["8545", "8533", "8531", "8538"]
for ch in chaves:
    d, fluxo = A.pull(ch)
    pasta = os.path.join(OUT, "live", ch)
    os.makedirs(pasta, exist_ok=True)
    json.dump(d, open(os.path.join(pasta, "_maestro.json"), "w", encoding="utf-8"), ensure_ascii=False)
    nomes = []
    for b in fluxo.get("config", []):
        nomes.append(b["name"])
        txt = b.get("jsonata") or ""
        if txt:
            open(os.path.join(pasta, b["name"] + ".txt"), "w", encoding="utf-8").write(txt)
    consts = [c.get("key") for c in fluxo.get("constants", [])]
    open(os.path.join(pasta, "_tree.txt"), "w", encoding="utf-8").write(
        "NOME: %s\nCRON: %s\n\nTREE:\n%s\n\nBLOCOS:\n%s\n\nCONSTANTES:\n%s\n" % (
            d["TMaestro"].get("Nome"), fluxo.get("cron"), (fluxo.get("tree") or "").replace(";", ";\n"),
            "\n".join(nomes), "\n".join(consts)))
    print(ch, d["TMaestro"].get("Nome"), "| blocos", len(nomes), "| fluxo", len(json.dumps(fluxo)), "bytes")
