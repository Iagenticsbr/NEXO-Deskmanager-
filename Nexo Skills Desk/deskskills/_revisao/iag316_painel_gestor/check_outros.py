# -*- coding: utf-8 -*-
"""Mede as paginas HTML de outros Maestros do hmg e o formato que o GET devolve. So leitura."""
import json, glob, os, requests
BK = sorted(glob.glob(r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\backups_desk\iagenticshmg-*"))[-1]
for f in sorted(glob.glob(os.path.join(BK, "maestros", "*.json"))):
    tm = json.load(open(f, encoding="utf-8")).get("TMaestro") or {}
    try:
        fl = json.loads(tm.get("Fluxo") or "{}")
    except Exception:
        continue
    pgs = [(b["name"], len(b.get("jsonata") or "")) for b in fl.get("config", []) if "html" in b["name"].lower() or (b.get("jsonata") or "").lstrip().lower().startswith("<!doctype")]
    if not pgs:
        continue
    url = tm.get("TokenGet")
    fmt = "-"
    if url:
        try:
            t = requests.get(url, timeout=60).text.lstrip()
            fmt = "HTML" if t[:1] == "<" else ("JSON " + t[:14])
            fmt += " len=%d" % len(t)
        except Exception as e:
            fmt = "erro " + str(e)[:40]
    print(tm.get("Chave"), tm.get("Nome")[:40], pgs, "| GET:", fmt)
