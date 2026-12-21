# -*- coding: utf-8 -*-
"""Uso: python grep_live.py <chave> <bloco> <padrao1> [padrao2 ...]  -> imprime linhas (numero: texto[:300])."""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ch, bl = sys.argv[1], sys.argv[2]
pats = sys.argv[3:]
L = open(os.path.join(AQUI, "out", "live", ch, bl + ".txt"), encoding="utf-8").read().split("\n")
print("linhas", len(L))
for i, l in enumerate(L):
    if any(p in l for p in pats):
        print("%d: %s" % (i, l[:300]))
