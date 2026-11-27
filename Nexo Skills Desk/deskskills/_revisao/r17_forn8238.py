# -*- coding: utf-8 -*-
import sys, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8238")
pa = {x["name"]: x for x in f["config"]}["PARSE_App"]["jsonata"]
i = pa.index("def process_submit")
seg = pa[i:i + 24000]
print("=== trechos de fornecedor no process_submit ===")
for ln in seg.split("\n"):
    if re.search(r"supplier|fornec|razao|cnpj_cad|contato|Observacoes|obs_forn|def process_supplier|def .*supplier", ln, re.I):
        print("  ", ln.strip()[:210])
