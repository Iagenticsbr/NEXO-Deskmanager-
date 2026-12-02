# -*- coding: utf-8 -*-
"""Gera novo/PARSE_Historicos.txt: aceita periodo personalizado (de/ate), sem mudar o resto."""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import periodo_bloco
src = open(os.path.join(AQUI, "live", "PARSE_Historicos.txt"), encoding="utf-8").read()
src = periodo_bloco.aplica(src, "PARSE_Historicos")
assert "{{" not in src
src.encode("cp1252")
os.makedirs(os.path.join(AQUI, "novo"), exist_ok=True)
open(os.path.join(AQUI, "novo", "PARSE_Historicos.txt"), "w", encoding="utf-8").write(src)
print("PARSE_Historicos novo:", len(src), "chars")
