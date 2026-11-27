# -*- coding: utf-8 -*-
"""SO LEITURA: mapa de Maestros/Tables da migracao, divergencias de colunas, constantes do NEXO no cvhhmg."""
import sys, json, re, os, base64
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
LOG = json.load(open(r"C:\Users\Bueno\Documents\deskskills\_revisao\migracao_cvhhmg_log.json", encoding="utf-8"))
print("mapa maestros:", json.dumps(LOG["mapa"]["maestros"], ensure_ascii=False))
est = LOG["estado"]
print("estado keys:", list(est.keys()))
for k, v in (est.get("tables") or {}).items():
    if isinstance(v, dict) and v.get("divergencias"):
        print("DIVERG table", k, "->", v.get("chave_destino"), v.get("titulo"), v["divergencias"])
for k, v in (est.get("maestros") or {}).items():
    if isinstance(v, dict):
        print("MAESTRO", k, "->", v.get("chave_destino"), v.get("titulo") or v.get("nome"), (v.get("avisos") or [])[:3])
A = Amb("cvhhmg"); A.login()
d, f = A.pull(98272)
CST = {c["key"]: c["value"] for c in f["constants"]}
print("NEXO CST keys:", sorted(CST))
fr = json.loads(base64.b64decode(CST.get("CST_NX_FRAMES_B64") or "e30=").decode())
print("FRAMES:", {k: (v[:60] + "..." + v[-12:]) if isinstance(v, str) else v for k, v in fr.items()})
print("secret presente:", bool(CST.get("CST_NX_SECRET")), "session secret:", bool(CST.get("CST_SESSION_SECRET")))
