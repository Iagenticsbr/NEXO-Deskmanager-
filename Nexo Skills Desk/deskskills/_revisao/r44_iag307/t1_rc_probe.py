# -*- coding: utf-8 -*-
"""Task 1e: le uma RFQ (T26) e procura a RC correspondente na T1 pela rota singular (so leitura).
Uso: python t1_rc_probe.py <chave_T26> [janela]"""
import sys, json
from _nx import Nexo
N = Nexo("hmg")
ch = int(sys.argv[1])
jan = int(sys.argv[2]) if len(sys.argv) > 2 else 120
q = N.um(26, ch)
print("T26", ch, json.dumps({k: v for k, v in q.items() if v not in ("", None)}, ensure_ascii=False)[:1500])
rc = str(q.get("Campo26", ""))
achou = []
for k in range(ch, ch - jan, -1):
    r = N.um(1, k)
    if r and str(r.get("Campo26", "")) == rc:
        achou.append(r)
        print("T1", k, "| rc", r.get("Campo26"), "| email", r.get("Campo51"), "| nome", r.get("Campo32"), "| pacote", r.get("Campo52"), "| status", r.get("Campo33"))
print("achadas:", len(achou))
if achou:
    print(json.dumps({k: v for k, v in achou[0].items() if v not in ("", None)}, ensure_ascii=False)[:1500])
