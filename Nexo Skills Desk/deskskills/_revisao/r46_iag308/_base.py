# -*- coding: utf-8 -*-
"""R46 / IAG-308 - reaproveita conexao/helpers da R44 (_env, _nx, t3_deploy) e as fontes da R45; codigo vivo em r44_iag307/out/live."""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(AQUI)
R44 = os.path.join(REV, "r44_iag307")
R45 = os.path.join(REV, "r45_iag309")
for p in (R44, os.path.join(R44, "src"), os.path.join(R45, "src"), os.path.join(AQUI, "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
from _env import Amb  # noqa: E402,F401
from _nx import Nexo  # noqa: E402,F401
LIVE = os.path.join(R44, "out", "live")
OUT = os.path.join(AQUI, "out")
os.makedirs(OUT, exist_ok=True)


def live(chave, bloco):
    return open(os.path.join(LIVE, str(chave), bloco + ".txt"), encoding="utf-8").read()
