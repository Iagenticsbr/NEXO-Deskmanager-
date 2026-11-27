# -*- coding: utf-8 -*-
"""S2: o historico/comentarios do Desk voltam com entidades HTML (acentos) -> decodificar antes de devolver."""
import os
AQUI = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(AQUI, "s2_suporte_backend.py"); s = open(p, encoding="utf-8").read()
if "html.unescape" in s:
    print("ja aplicado"); raise SystemExit
pares = [(" import requests, json, re, time, hmac, hashlib, base64, zlib, ast\n", " import requests, json, re, time, hmac, hashlib, base64, zlib, ast, html\n"),
         ('"texto": str(x.get("Descricao") or "")[:6000],', '"texto": html.unescape(str(x.get("Descricao") or ""))[:6000],'),
         ('it["interna"] = str(x.get("ObservacaoInterna") or "")[:8000]', 'it["interna"] = html.unescape(str(x.get("ObservacaoInterna") or ""))[:8000]'),
         ('"texto": str(c.get("Conteudo") or "")[:3000]}', '"texto": html.unescape(str(c.get("Conteudo") or ""))[:3000]}')]
for a, n in pares:
    assert s.count(a) == 1, a[:50]
    s = s.replace(a, n)
open(p, "w", encoding="utf-8").write(s); print("ok")
