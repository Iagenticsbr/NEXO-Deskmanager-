# -*- coding: utf-8 -*-
"""SO LEITURA: estrutura do Maestro NEXO (98272) no cvhhmg; como trata portal x operador; masters e PERFIL."""
import sys, json, re, os
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
OUT = r"C:\Users\Bueno\Documents\deskskills\_revisao\r41_cvhhmg"
A = Amb("cvhhmg"); A.login()
d, f = A.pull(98272)
json.dump(d, open(os.path.join(OUT, "maestro-98272.json"), "w", encoding="utf-8"), ensure_ascii=False)
s = json.dumps(f, ensure_ascii=False)
print("tamanho fluxo:", len(s))
nodes = f.get("drawflow", {}).get("Home", {}).get("data", {}) if isinstance(f, dict) else {}
if not nodes:
    print("chaves fluxo:", list(f.keys())[:20])
for k, n in nodes.items():
    dd = n.get("data", {}) or {}
    print(k, n.get("name"), dd.get("nome") or dd.get("name") or dd.get("titulo") or "", [o for o in (n.get("outputs") or {})])
for pat in ("usuario_cod", "Portal do Solicitante", "nx_masters", "cliente_cod", "operador_cod", "TablesMaestro21", "BEGIN_init"):
    print(pat, len(re.findall(re.escape(pat), s)))
for m in re.finditer(r"Portal do Solicitante", s):
    print("CTX:", s[max(0, m.start() - 600):m.start() + 100].replace("\\n", "\n")[:700]); break
m = re.search(r'nx_masters[^,]{0,200}', s); print("masters:", m.group(0) if m else None)
