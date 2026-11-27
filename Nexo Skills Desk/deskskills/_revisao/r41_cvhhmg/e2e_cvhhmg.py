# -*- coding: utf-8 -*-
"""Roda o E2E-01 do Nexo no cvhhmg (ctx em e2e_cvhhmg_ctx.py)."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e2e_cvhhmg_ctx import E, ctx, TOKEN, AQUI
linhas = []
def emit(t):
    print(t, flush=True); linhas.append(t)
emit("Ambiente: cvhhmg | inicio %s" % time.strftime("%d/%m/%Y %H:%M:%S"))
ok, etapas = E.run(ctx, emit)
tot, det = E.scan_residuo(TOKEN)
emit("\nRESIDUO [TESTE REG] apos limpeza: %d %s" % (tot, det))
emit("RESULTADO: %s (%d/%d etapas OK) | fim %s" % ("PASSOU" if ok else "FALHOU", sum(1 for e in etapas if e[1]), len(etapas), time.strftime("%H:%M:%S")))
json.dump({"ok": ok, "etapas": etapas, "residuo": tot, "log": linhas}, open(os.path.join(AQUI, "e2e_cvhhmg_resultado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
