# -*- coding: utf-8 -*-
"""R21 (SO LEITURA): como os Maestros dos embeds que funcionam (8704, 8653) decidem pagina x API."""
import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
from _dm_conn import login
tok = login()
for k in ("8704", "8653", "8923"):
    d, f, tok = dd.pull(k, tok)
    print("=====", k, "tree:", f.get("tree"))
    for b in f.get("config") or []:
        info = {kk: (vv if not isinstance(vv, str) or len(vv) < 300 else vv[:700] + "...(%d)" % len(vv)) for kk, vv in b.items()}
        print(" -", json.dumps(info, ensure_ascii=True)[:1200])
