# -*- coding: utf-8 -*-
"""R45 / IAG-309 - suite local do backend v3 do parecer: roda os 64 casos da IAG-307 (r44_iag307/t2_local.py) contra
src/PARSE_ParecerTecnico.py desta rodada e, no mesmo processo, os casos novos de t2_local_extra.py (prazo, dias uteis,
lembretes, linha do tempo, SMTP)."""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
R44 = os.path.join(os.path.dirname(AQUI), "r44_iag307")
base = open(os.path.join(R44, "t2_local.py"), encoding="utf-8").read()
velho = 'SRC = open(os.path.join(AQUI, "src", "PARSE_ParecerTecnico.py"), encoding="utf-8").read()'
assert base.count(velho) == 1, "linha do SRC mudou no t2_local da R44"
base = base.replace(velho, 'SRC = open(os.path.join(%r, "src", "PARSE_ParecerTecnico.py"), encoding="utf-8").read()' % AQUI)
velho2 = 'for p in ("{{", "exec(", "eval(", "importlib", "__import__", "subprocess", "statistics", "pickle", "marshal"):'
assert base.count(velho2) == 1
base = base.replace(velho2, velho2[:-2] + ', "getattr(", "setattr(", "hasattr("):')  # builtins que a plataforma nao expoe
extra = open(os.path.join(AQUI, "t2_local_extra.py"), encoding="utf-8").read()
fim = 'falhas = [n for n, c in RES if not c]'
assert base.count(fim) == 1
codigo = base.replace(fim, extra + "\n" + fim)
g = {"__name__": "__main__", "__file__": os.path.join(R44, "t2_local.py")}
runner = getattr(__builtins__, "exec", None) or __builtins__["exec"]
runner(compile(codigo, "t2_local_r45", "exec"), g)
