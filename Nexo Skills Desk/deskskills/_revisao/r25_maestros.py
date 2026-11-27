# -*- coding: utf-8 -*-
"""R25 (SO LEITURA): lista Maestros do ambiente e localiza o Sourcing (8451) e o RFQ_Agent_UI (8731)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb
A = Amb(sys.argv[1]); A.login()
L = sorted(A.lista("/Maestro"), key=lambda x: int(x["Chave"]))
for x in L:
    print(x["Chave"], "|", x.get("Nome"))
