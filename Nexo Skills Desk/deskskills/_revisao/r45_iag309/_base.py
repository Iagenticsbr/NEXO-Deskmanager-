# -*- coding: utf-8 -*-
"""R45 / IAG-309 - reaproveita a conexao e os helpers da R44 (r44_iag307/_env.py e _nx.py) e o codigo vivo puxado em r44_iag307/out/live."""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
R44 = os.path.join(os.path.dirname(AQUI), "r44_iag307")
for p in (R44, os.path.join(R44, "src"), os.path.join(AQUI, "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
from _env import Amb  # noqa: E402,F401
from _nx import Nexo  # noqa: E402,F401
LIVE = os.path.join(R44, "out", "live")
OUT = os.path.join(AQUI, "out")
os.makedirs(OUT, exist_ok=True)


def live(chave, bloco):
    return open(os.path.join(LIVE, str(chave), bloco + ".txt"), encoding="utf-8").read()
