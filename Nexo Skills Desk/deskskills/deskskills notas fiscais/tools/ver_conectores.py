# -*- coding: utf-8 -*-
"""Lista connector models (templates) e decodifica os de OCR / IA / Vision / Files (somente leitura)."""
import os, sys, json, base64, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb
A = Amb(); A.login()
r = A.post("/Maestro/connectormodel", {"Ajax": "true"}, Menu="CronMaestro", Modal="CronMaestro", Name="TCronMaestro[ConnectorModel]", App="Panel")
itens = r.get("root") or r if isinstance(r, list) else r.get("root") or []
print("total", len(itens))
for x in itens:
    t = str(x.get("text"))
    if re.search(r"(?i)ocr|vision|ia |ia$|files|base64|smtp", t):
        try:
            d = base64.b64decode(x["id"]).decode("utf-8", "replace")
        except Exception:
            d = str(x.get("id"))[:200]
        d = re.sub(r'(?i)("(authorization|password|senha|token)"\s*:\s*")[^"]*', r"\1***", d)
        print("==", t, "\n", d[:900])
