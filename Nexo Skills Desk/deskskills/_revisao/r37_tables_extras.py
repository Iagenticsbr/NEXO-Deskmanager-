# -*- coding: utf-8 -*-
"""R37 (SO LEITURA): as Tables Nexo_* que o analisador NAO liga a nenhum Maestro sao mesmo sem uso?
Procura o numero/titulo delas nos fluxos (inclui constantes _B64) dos 15 Maestros do Nexo."""
import sys, os, json, re, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb
A = amb("iagentics")
NEXO = [8162, 8195, 8197, 8238, 8276, 8286, 8451, 8474, 8495, 8557, 8653, 8657, 8684, 8704, 8784]
EXTRAS = {19: "Nexo_Assets", 29: "Nexo_Alcada_Config_v2", 31: "Nexo_Alcada_Config_v3", 38: "Nexo_Config_AprovadorObrigatorio",
          40: "Nexo_Compradores_Config_v2", 42: "Nexo_Perfis"}
txt = {}
for k in NEXO:
    d, fl = A.pull(k)
    t = json.dumps(fl, ensure_ascii=False)
    for c in fl.get("constants") or []:
        if str(c.get("key", "")).endswith("_B64"):
            try: t += base64.b64decode(c["value"]).decode("utf-8", "replace")
            except Exception: pass
    txt[k] = t
for n, nome in EXTRAS.items():
    hits = []
    for k, t in txt.items():
        for pat in (r"TablesMaestro%d(?!\d)" % n, r"\b%s\b" % re.escape(nome), r"\b0000%02d\b" % n, r"TID\w*\s*=\s*%d\b" % n, r"[\"' ,(]%d[\"' ,)]" % n):
            for m in re.finditer(pat, t):
                hits.append((k, t[max(0, m.start() - 50): m.end() + 30].replace("\\n", " ")[:110]))
    print("Table %d %s: %d ocorrencias" % (n, nome, len(hits)))
    for h in hits[:4]:
        print("    ", h[0], "|", h[1].encode("ascii", "replace").decode())
