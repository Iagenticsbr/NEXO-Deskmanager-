# -*- coding: utf-8 -*-
"""R23 (SO LEITURA): na casca do 8238, como o item 'Abertura de RC' (rc) entra no menu."""
import sys, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
d, f, _ = dd.pull(sys.argv[1] if len(sys.argv) > 1 else "8238")
h = dd.bloco(f, "PARSE_External_MiniApp")["jsonata"]
for m in re.finditer(r"id:'rc'|'rc'\s*[:,\]]|v:'rc'|\.rc\b", h):
    print(m.start(), h[max(0, m.start() - 300):m.start() + 300].replace("\n", " "))
    print("---")
