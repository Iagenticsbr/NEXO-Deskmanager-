# -*- coding: utf-8 -*-
"""R27: analisador estatico de IA (mesmo codigo que vai no backend da Calculadora), testado nos 16 Maestros salvos em r20_inv.
Nao acessa a rede."""
import json, glob, os, re, base64, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "r27_calc_backend.py"), encoding="utf-8").read()
# extrai so as funcoes puras do analisador (entre os marcadores)
ini = src.index("# >>> ANALISADOR"); fim = src.index("# <<< ANALISADOR")
bloco = "\n".join(l[1:] if l.startswith(" ") else l for l in src[ini:fim].split("\n"))
g = {}
exec("import json, re, base64, ast\nAI_URL = 'deskmanager.ai.prompt'\n" + bloco, g)
tot = 0
for fn in sorted(glob.glob(os.path.join(AQUI, "r20_inv", "maestro_*.json"))):
    d = json.load(open(fn, encoding="utf-8"))
    tm = d.get("TMaestro") or d
    fl = json.loads(tm["Fluxo"]) if isinstance(tm.get("Fluxo"), str) else d
    a = g["analisar_ia"](fl)
    if "-v" in sys.argv and a["blocos"]:
        for b in a["blocos"]:
            print("   PONTOS", b["bloco"], ascii(b.get("pontos"))[:600])
    if a["blocos"]:
        print("=== %s %s  pontos=%d" % (tm.get("Chave"), ascii(tm.get("Nome")), a["pontos"]))
        for b in a["blocos"]:
            print("   %-32s tipo=%-6s sempre=%s laco=%s metodo=%s acoes=%s" % (b["bloco"], b["tipo"], b["sempre"], b["laco"], b["metodo"], ascii(b["acoes"])[:400]))
        tot += a["pontos"]
        pa = g["ia_por_acao"](a)
        print("   POR ACAO:", ascii({k: (v["min"], v["max"]) for k, v in pa.items()})[:700])
print("total pontos de IA:", tot)
