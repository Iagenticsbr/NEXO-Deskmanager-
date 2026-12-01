# -*- coding: utf-8 -*-
"""R44 / IAG-307 - conexao com o ambiente usando o .env desta copia da pasta (nao imprime segredos).
Reaproveita _revisao/r23_env.Amb, so trocando a pasta onde o .env.<amb> fica."""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
REV = os.path.dirname(AQUI)
RAIZ = os.path.dirname(REV)
sys.path.insert(0, REV)
import r23_env  # noqa: E402
r23_env.BASE = os.path.join(RAIZ, "maestro-desk-manager")
r23_env.BK = os.path.join(REV, "backups")
Amb = r23_env.Amb
OUT = os.path.join(AQUI, "out")
os.makedirs(OUT, exist_ok=True)
