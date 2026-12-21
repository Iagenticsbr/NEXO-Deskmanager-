# -*- coding: utf-8 -*-
"""R46 / IAG-308 - suite local do backend v4 do parecer: casos da IAG-307 (r44) + IAG-309 (r45) + IAG-308 (este)."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(AQUI)
R44, R45 = os.path.join(REV, "r44_iag307"), os.path.join(REV, "r45_iag309")
base = open(os.path.join(R44, "t2_local.py"), encoding="utf-8").read()
velho = 'SRC = open(os.path.join(AQUI, "src", "PARSE_ParecerTecnico.py"), encoding="utf-8").read()'
assert base.count(velho) == 1
base = base.replace(velho, 'SRC = open(os.path.join(%r, "src", "PARSE_ParecerTecnico.py"), encoding="utf-8").read()' % AQUI)
velho2 = 'for p in ("{{", "exec(", "eval(", "importlib", "__import__", "subprocess", "statistics", "pickle", "marshal"):'
assert base.count(velho2) == 1
base = base.replace(velho2, velho2[:-2] + ', "getattr(", "setattr(", "hasattr("):')
extra = open(os.path.join(R45, "t2_local_extra.py"), encoding="utf-8").read() + "\n" + open(os.path.join(AQUI, "t2_local_extra.py"), encoding="utf-8").read()
fim = 'falhas = [n for n, c in RES if not c]'
assert base.count(fim) == 1
g = {"__name__": "__main__", "__file__": os.path.join(R44, "t2_local.py")}
runner = getattr(__builtins__, "exec", None) or __builtins__["exec"]
runner(compile(base.replace(fim, extra + "\n" + fim), "t2_local_r46", "exec"), g)
