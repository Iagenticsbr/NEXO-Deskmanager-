# -*- coding: utf-8 -*-
"""POG: sonda SO LEITURA: registro completo dos embeds 000005 (aba Space) e 000004 (portal) + final de um bloco python."""
import json
from r23_env import Amb
A = Amb("hmg"); A.login()
for ch in ("000005", "000004"):
    e = A.um("/EmbedMaestro", ch)
    print(ch, json.dumps(e, ensure_ascii=False)[:1500])
d, f = A.pull(8543)
b = [x for x in f["config"] if x["name"] == "PARSE_Resumo"][0]["jsonata"]
print("FIM PY:", b[-200:])
