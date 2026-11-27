# -*- coding: utf-8 -*-
"""R36 (SO LEITURA): mostra onde o fluxo do 8238 (NEXO) referencia o webhook do agente 8936. Mascara o token."""
import sys, os, json, re, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r28_env import amb
A = amb("iagentics")
d, fl = A.pull(8238)
pat = re.compile(r"iagentics\.8936\.[A-Za-z0-9]{8,}")
for c in fl.get("constants") or []:
    k, v = str(c.get("key")), str(c.get("value"))
    txt = v
    if k.endswith("_B64"):
        try: txt = base64.b64decode(v).decode("utf-8", "replace")
        except Exception: pass
    if k.endswith("_LZSS"):
        txt = "(LZSS, nao decodificado aqui) " + ("tem 8936" if "8936" in v else "")
    for m in pat.finditer(txt):
        print("CONSTANTE", k, "| contexto:", pat.sub("iagentics.8936.***", txt[max(0, m.start() - 120): m.end() + 60]).replace("\n", " "))
    if "8936" in txt and not pat.search(txt):
        print("CONSTANTE", k, "menciona 8936 sem token")
for b in fl.get("config") or []:
    s = json.dumps(b, ensure_ascii=False)
    for m in pat.finditer(s):
        print("BLOCO", b.get("name") or b.get("id"), "| contexto:", pat.sub("iagentics.8936.***", s[max(0, m.start() - 160): m.end() + 40]))
