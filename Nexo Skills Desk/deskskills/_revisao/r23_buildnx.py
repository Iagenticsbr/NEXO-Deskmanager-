# -*- coding: utf-8 -*-
"""R23 (SO LEITURA): como o 8238 decide quem ve a 'Abertura de RC' (build_nx / exige / VALIDOS)."""
import sys, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
d, f, _ = dd.pull("8238")
print("tree:", f.get("tree")[:600])
print("cron:", f.get("cron"), "| constantes:", [c.get("key") for c in f.get("constants") or []])
for b in f["config"]:
    j = b.get("jsonata") or ""
    for kw in ("exige", "VALIDOS", "def build_nx", "solicitante"):
        for m in re.finditer(re.escape(kw), j):
            pass
    if "build_nx" in j or "exige" in j:
        i = j.find("def build_nx")
        print("\n===== bloco", b["name"], len(j))
        print(j[i:i + 6000] if i >= 0 else j[:3000])
