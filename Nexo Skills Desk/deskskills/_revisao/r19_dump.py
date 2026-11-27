# -*- coding: utf-8 -*-
"""R19 (leitura local): grava cada bloco relevante como arquivo texto para leitura."""
import os, json
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r19_live")
OUT = os.path.join(D, "blocos"); os.makedirs(OUT, exist_ok=True)
for fn in os.listdir(D):
    if not fn.endswith(".json"):
        continue
    k = fn[:-5]
    d = json.load(open(os.path.join(D, fn), encoding="utf-8"))
    f = json.loads(d["TMaestro"]["Fluxo"])
    for b in f["config"]:
        t = b.get("jsonata")
        if not t:
            continue
        if not isinstance(t, str):
            t = json.dumps(t, ensure_ascii=False, indent=1)
        open(os.path.join(OUT, "%s__%s.txt" % (k, b["name"])), "w", encoding="utf-8").write(t)
print(len(os.listdir(OUT)))
