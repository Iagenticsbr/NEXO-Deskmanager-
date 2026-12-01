# -*- coding: utf-8 -*-
"""Task 1a: testa login no hmg e lista os Maestros do Nexo (so leitura)."""
import json, os
from _env import Amb, OUT
A = Amb("hmg")
A.login()
print("login OK no", A.prefixo)
ms = A.lista("/Maestro")
ms.sort(key=lambda x: int(x["Chave"]))
for m in ms:
    print(m["Chave"], "|", m.get("Nome"))
json.dump(ms, open(os.path.join(OUT, "maestros_hmg.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
