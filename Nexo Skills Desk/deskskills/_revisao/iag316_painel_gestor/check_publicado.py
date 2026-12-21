# -*- coding: utf-8 -*-
"""Confere se os blocos do 8543 no Desk sao exatamente os que eu publiquei (novo/). So leitura.
Se alguem mexeu depois, mostra quais blocos mudaram."""
import json, sys, os
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["x"]
exec(open(os.path.join(AQUI, "deploy.py"), encoding="utf-8").read().split("args = sys.argv")[0])
d, at = pull()
B = {b["name"]: b for b in at["config"]}
for n in ["PARSE_Dashboards", "PARSE_Page_Html"]:
    meu = open(os.path.join(AQUI, "novo", n + ".txt"), encoding="utf-8").read()
    print(n, "igual ao publicado:", B[n]["jsonata"] == meu, len(B[n]["jsonata"]), len(meu))
o = json.loads(json.load(open(os.path.join(AQUI, "live", "8543_original.json"), encoding="utf-8"))["TMaestro"]["Fluxo"])
O = {b["name"]: b for b in o["config"]}
outros = [n for n in B if n not in ("PARSE_Dashboards", "PARSE_Page_Html") and B[n] != O.get(n)]
print("outros blocos mudaram desde o original:", outros or "nenhum", "| tree igual:", at["tree"] == o["tree"])
