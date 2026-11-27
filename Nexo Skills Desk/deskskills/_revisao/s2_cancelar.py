# -*- coding: utf-8 -*-
"""S2: cancela um chamado de teste pelo backend do Suporte (local, API real). Uso: python s2_cancelar.py 1026-000004"""
import os, sys, json, time, hmac, hashlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import s2_build as sb
from r28_env import amb
A = amb("iagentics"); st = sb.estado()
mg = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json"), encoding="utf-8"))
code = sb.suporte(mg["segredo"], mg["operadores"], mg["mgr_tid"], st["sup_tid"], "", st["autocats"])
m = "4|%d" % (int(time.time()) + 3600); tk = m + "|" + hmac.new(mg["segredo"].encode(), m.encode(), hashlib.sha256).hexdigest()
for cod in sys.argv[1:]:
    g = {"memoria": {"BEGIN_init": {"acao": "tk_mover", "ticket": tk, "cod": cod, "etapa": "cancelado", "mensagem": "Chamado de teste cancelado.", "notificar": "N"},
                     "PARSE_Authorization": {"Authorization": A.tok}}}
    exec(code.split("\n", 1)[1], g); print(cod, g["resultado"].get("ok"), g["resultado"].get("erro") or g["resultado"]["ticket"]["etapa"])
