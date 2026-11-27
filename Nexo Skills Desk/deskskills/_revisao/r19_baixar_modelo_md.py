# -*- coding: utf-8 -*-
"""R19 (SO LEITURA): baixa o modelo de Master Data gerado pelo proprio sistema (8276 baixar_modelo) e grava na raiz pedida."""
import os, re, json, base64, requests, sys
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r19_live", "blocos")
DEST = sys.argv[1]
h = open(os.path.join(D, "8276__PARSE_Page_Html.txt"), encoding="utf-8").read()
m = re.search(r"MAESTRO_URL\s*=\s*['\"]([^'\"]+)['\"]", h)
url = m.group(1)
r = requests.post(url, json={"acao": "MasterData", "sub_acao": "baixar_modelo"}, timeout=90)
d = r.json()
if isinstance(d, dict) and "arquivo_base64" not in d:
    d = d.get("resultado") or d.get("response") or d
raw = base64.b64decode(d["arquivo_base64"])
p = os.path.join(DEST, d.get("nome_arquivo") or "modelo_masterdata_nexo.csv")
open(p, "wb").write(raw)
print("OK", p, len(raw))
print(raw.decode("utf-8-sig"))
