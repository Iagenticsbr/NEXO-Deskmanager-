# -*- coding: utf-8 -*-
"""R20 (leitura local): chaves de registro fixas no codigo e usos de TablesMaestro%d (como o numero da table chega)."""
import json, re, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r20_inv")
for fn in sorted(os.listdir(D)):
    if not fn.startswith("maestro_"):
        continue
    f = json.loads(json.load(open(os.path.join(D, fn), encoding="utf-8"))["TMaestro"]["Fluxo"])
    for b in f["config"]:
        t = b.get("jsonata") if isinstance(b.get("jsonata"), str) else json.dumps(b, ensure_ascii=False)
        for m in re.finditer(r"""["']Chave["']\s*:\s*["']?(\d{2,})""", t):
            print(fn[8:-5], b["name"], "CHAVE FIXA", m.group(1), "|", t[max(0, m.start() - 90):m.end() + 20].replace("\n", " "))
        for m in re.finditer(r"""TablesMaestro%d["']\s*%\s*\(?\s*([A-Za-z_0-9]+)|TablesMaestro%s["']\s*%\s*\(?\s*([A-Za-z_0-9]+)""", t):
            print(fn[8:-5], b["name"], "PCT ->", m.group(1) or m.group(2))
        for m in re.finditer(r"""TablesMaestro["']\s*\+\s*([A-Za-z_0-9\.\(\)]+)""", t):
            print(fn[8:-5], b["name"], "CONCAT ->", m.group(1))
