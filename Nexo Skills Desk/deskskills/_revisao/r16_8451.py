# -*- coding: utf-8 -*-
"""R16 (leitura): codigo do 8451 (sugestao/busca de fornecedores) e uso no front do 8195."""
import sys, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8451")
by = {b["name"]: b for b in f["config"]}
print("blocos:", [b["name"] for b in f["config"]])
print("\narvore:")
for p in f["tree"].split(";"):
    print("  ", p[-120:])
for n in ("PARSE_Sugerir_Fornecedores", "PARSE_Buscar_Fornecedor_IA"):
    c = by[n]["jsonata"]
    print("\n=====", n, len(c), "bytes | grava:", bool(re.search(r"requests\.(put|delete)|\.put\(", c)), "| response_model:", json.dumps(by[n].get("response_model"))[:200])
    print(c[:6500])
