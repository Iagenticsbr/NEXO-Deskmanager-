# -*- coding: utf-8 -*-
"""Leitura dos crons de autenticacao (mascara segredos)."""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb
A = Amb(); A.login()
for ch in sys.argv[1:] or ["000003"]:
    c = A.um("/CronMaestro", ch)
    t = c.get("TCronMaestro", {})
    req = t.get("Request", "")
    req = re.sub(r'(?i)("(Authorization|PublicKey)"\s*:\s*")[^"]+', r"\1***", req)
    req = re.sub(r'(?is)("key"\s*:\s*"Authorization"\s*,\s*"value"\s*:\s*")[^"]+', r"\1***", req)
    print(ch, t.get("Nome"), "tipo", t.get("Tipo"), "maestro", t.get("CodMaestro"))
    print("  req:", req[:700])
    print("  rm:", t.get("ResponseModel", "")[:300])
    print("  cron:", c.get("TCron"))
    print("  chaves:", list(t.keys()))
