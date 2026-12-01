# -*- coding: utf-8 -*-
"""Uso: python show_live.py <chave> <bloco> <linha_ini> <linha_fim> [max_chars]  (mascara tokens de webhook)."""
import os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
ch, bl, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
mx = int(sys.argv[5]) if len(sys.argv) > 5 else 3000
L = open(os.path.join(AQUI, "out", "live", ch, bl + ".txt"), encoding="utf-8").read().split("\n")
for i in range(a, min(b, len(L))):
    s = re.sub(r"token=[A-Za-z0-9._-]+", "token=***", L[i])
    print("%d: %s" % (i, s[:mx]))
