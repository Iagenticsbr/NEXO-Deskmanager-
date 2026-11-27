# -*- coding: utf-8 -*-
"""R20 (leitura local): onde aparecem URLs de webhook, chaves de Maestro, prefixo e numeros de Table nos fluxos. Mascara tokens."""
import os, json, re, sys, collections
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r20_inv")
def mask(s): return re.sub(r"([A-Za-z0-9]{6})[A-Za-z0-9]{20,}", r"\1…", s)
alvo = sys.argv[1] if len(sys.argv) > 1 else "hooks"
for fn in sorted(os.listdir(D)):
    if not fn.startswith("maestro_"): continue
    d = json.load(open(os.path.join(D, fn), encoding="utf-8"))
    tm = d["TMaestro"]; f = json.loads(tm["Fluxo"]); k = fn[8:-5]
    if alvo == "hooks":
        print("==", k, tm["Nome"], "| Token proprio:", mask(str(tm.get("Token")))[:90], "| TokenGet:", mask(str(tm.get("TokenGet")))[:90])
        for b in f["config"]:
            t = json.dumps(b, ensure_ascii=False)
            for m in re.finditer(r"lambda-url[^\"' \\]*|iagentics\.\d{4}\.[A-Za-z0-9]+|\bMaestro\d{4}\b|['\"/=](8\d{3})['\"&?/]", t):
                print("   ", b["name"], mask(t[max(0, m.start() - 80): m.end() + 30]).replace("\n", " "))
        for c in f.get("constants") or []:
            v = str(c.get("value"))
            if re.search(r"https?://|8\d{3}|iagentics", v):
                print("    CONST", c.get("key"), mask(v)[:160])
    else:
        for b in f["config"]:
            t = b.get("jsonata") if isinstance(b.get("jsonata"), str) else json.dumps(b, ensure_ascii=False)
            for m in re.finditer(r"TablesMaestro%d|TablesMaestro%s|TablesMaestro\"\s*\+|TablesMaestro' *\+|TablesMaestro\{", t):
                print(k, b["name"], "|", t[max(0, m.start() - 160): m.end() + 120].replace("\n", " ⏎ "))
