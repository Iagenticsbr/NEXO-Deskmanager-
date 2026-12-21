# -*- coding: utf-8 -*-
"""Busca a pagina do 8543 pelo webhook GET e mostra o formato da resposta. So leitura."""
import json, glob, os, base64, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(AQUI, "live", "8543_original.json"), encoding="utf-8"))["TMaestro"]
url = d.get("TokenGet") or (d["Token"] + "&get=true")
r = requests.get(url, timeout=90)
t = r.text
print("status", r.status_code, "| content-type", r.headers.get("content-type"), "| len", len(t))
print("inicio:", t[:60].replace("\n", " "))
if t.lstrip().startswith("{"):
    j = json.loads(t)
    print("chaves:", list(j.keys()))
    for k, v in j.items():
        if isinstance(v, str) and len(v) > 1000:
            raw = base64.b64decode(v)
            print(k, "decodificado:", len(raw), "bytes | inicio:", raw[:40])
            novo = open(os.path.join(AQUI, "novo", "PARSE_Page_Html.txt"), encoding="utf-8").read()
            for enc in ("utf-8", "cp1252", "latin-1"):
                try:
                    print("  igual ao novo (%s)?" % enc, raw.decode(enc) == novo)
                except Exception as e:
                    print("  ", enc, "falhou", str(e)[:80])
