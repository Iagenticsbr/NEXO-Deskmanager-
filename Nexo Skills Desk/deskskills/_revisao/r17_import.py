# -*- coding: utf-8 -*-
"""R17 (leitura): onde fornecedores sao criados/importados - para exigir a descricao."""
import sys, re, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, t = dd.pull("8784")
b = {x["name"]: x for x in f["config"]}
c = b["PARSE_ImportarFornecedores"]["jsonata"]
i = c.index("r = _nx_guard(")
print("===== 8784 ImportarFornecedores", len(c))
print(c[i:i + 6200])
h = b["PARSE_Page_Html"]["jsonata"]
print("\n===== 8784 front: importar fornecedores")
for m in re.finditer(r"ImportarFornecedores|modeloForn|baixarModeloForn|function [A-Za-z]*[Ff]orn[A-Za-z]*\(", h):
    print(m.start(), h[max(0, m.start() - 60):m.start() + 120].replace("\n", " "))
