# -*- coding: utf-8 -*-
"""Uso: python fn_live.py <chave> <bloco> <trecho> [n_chars]  -> imprime n_chars a partir de cada ocorrencia do trecho."""
import os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ch, bl, pat = sys.argv[1], sys.argv[2], sys.argv[3]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 1500
t = open(os.path.join(AQUI, "out", "live", ch, bl + ".txt"), encoding="utf-8").read()
i = t.find(pat)
k = 0
while i >= 0 and k < 4:
    print("== @%d" % i)
    print(re.sub(r"token=[A-Za-z0-9._-]+", "token=***", t[i:i + n]))
    i = t.find(pat, i + 1)
    k += 1
