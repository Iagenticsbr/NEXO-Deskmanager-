"""Tenta ver se o 8495 foi disparado recentemente (pela resposta ao Reply-To).
Tenta o endpoint de logs; se exigir cookie de sessao, reporta isso claramente.
Nao expoe segredos.
"""
import json, urllib.parse
from _dm_conn import login, _req, HOST_ENV

t = login()

def tenta(endpoint, body, label):
    try:
        r = _req(HOST_ENV + endpoint, data=body,
                 headers={"Authorization": t,
                          "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                          "X-Requested-With": "XMLHttpRequest"}, method="POST")
        print("== %s -> OK (%d chars) ==" % (label, len(r)))
        print(r[:1500])
    except Exception as e:
        print("== %s -> ERRO: %s ==" % (label, str(e)[:160]))

# tentativa 1: Logs/lista (segundo a doc, exige cookie de sessao)
tenta("/Logs/lista",
      "Chave=8495&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel",
      "Logs/lista 8495")

out = []
open("_logs_out.txt", "w", encoding="utf-8").write("(ver stdout)")
