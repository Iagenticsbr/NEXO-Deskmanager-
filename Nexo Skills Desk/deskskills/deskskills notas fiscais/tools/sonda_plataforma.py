# -*- coding: utf-8 -*-
"""Sondas SOMENTE LEITURA: paginacao do /lista de Tables e tipos de coluna usados para textos longos."""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb
import requests
A = Amb(); A.login()
for tid in (17, 21, 10):
    t0 = time.time()
    r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=A.H(), json={"Pesquisa": "", "Ativo": "1"}, timeout=90)
    j = r.json()
    root = j.get("root") or []
    tam = max([len(json.dumps(x, ensure_ascii=False)) for x in root] or [0])
    print("T%d: total=%s root=%d maior_linha=%d bytes resp=%d KB %.1fs chaves_extra=%s" % (
        tid, j.get("total"), len(root), tam, len(r.content) // 1024, time.time() - t0, [k for k in j.keys() if k not in ("root", "total")]))
for ch in ("000021", "000005", "000010"):
    c = A.um("/TablesCMaestro", ch)
    print(ch, (c.get("TTableCMaestro") or {}).get("Titulo"), "Anexo=", (c.get("TTableCMaestro") or {}).get("Anexo"))
    for col in c.get("TColunas") or []:
        print("   ", col.get("name"), col.get("type"), col.get("label"))
    print("   TPerms:", json.dumps(c.get("TPerms"), ensure_ascii=False)[:300])
