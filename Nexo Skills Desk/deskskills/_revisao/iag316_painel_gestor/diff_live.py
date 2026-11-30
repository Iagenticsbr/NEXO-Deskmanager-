# -*- coding: utf-8 -*-
"""Compara os blocos do 8543 no Desk (agora) com a copia em live/. So leitura.
Com --atualizar: salva a versao atual do Desk em live/ (base para refazer os patches)."""
import json, difflib, sys, os
AQUI = os.path.dirname(os.path.abspath(__file__))
ATUALIZAR = "--atualizar" in sys.argv
sys.argv = ["x"]
exec(open(os.path.join(AQUI, "deploy.py"), encoding="utf-8").read().split("args = sys.argv")[0])
d, at = pull()
o = json.loads(json.load(open(os.path.join(AQUI, "live", "8543_original.json"), encoding="utf-8"))["TMaestro"]["Fluxo"])
print("tree igual:", at["tree"] == o["tree"], "| blocos:", [b["name"] for b in at["config"]] == [b["name"] for b in o["config"]])
for x, y in zip(o["config"], at["config"]):
    if x != y:
        a, b = y.get("jsonata", ""), x.get("jsonata", "")
        df = [l for l in difflib.unified_diff(b.splitlines(), a.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
        print("%s: %d linhas mudaram (+%d / -%d)" % (x["name"], len(df), sum(1 for l in df if l[0] == "+"), sum(1 for l in df if l[0] == "-")))
        for l in [l for l in df if l[0] == "-"][:10]:
            print("    ", l[:150])
        hunks = [l for l in difflib.unified_diff(b.splitlines(), a.splitlines(), lineterm="", n=0) if l.startswith("@@")]
        print("    trechos:", hunks[:8])
if ATUALIZAR:
    json.dump(d, open(os.path.join(AQUI, "live", "8543_original.json"), "w", encoding="utf-8"), ensure_ascii=False)
    for b in at["config"]:
        if b["name"].startswith("PARSE_") and b["name"] != "PARSE_ConfigNX":
            open(os.path.join(AQUI, "live", b["name"] + ".txt"), "w", encoding="utf-8").write(b["jsonata"])
    print("live/ atualizado com a versao do Desk")
