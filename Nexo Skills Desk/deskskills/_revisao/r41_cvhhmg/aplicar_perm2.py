# -*- coding: utf-8 -*-
"""cvhhmg embed 000005: grava PermUsu com os 38 solicitantes testando os formatos de escrita aceitos.
Sempre envia CodMaestro='98272' (formato de escrita) para nao desligar o embed do NEXO."""
import sys, os, json, time, glob, urllib.parse
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__))
A = Amb("cvhhmg"); A.login()
bk = json.load(open(sorted(glob.glob(os.path.join(AQUI, "backup-embed-000005-*.json")))[0], encoding="utf-8"))
pessoas = json.load(open(os.path.join(AQUI, "sonda2.json"), encoding="utf-8"))["pessoas"]
ids = [str(p["achados"][0]["Chave"]) for p in pessoas]
base = {k: v for k, v in bk.items() if k not in ("ID", "TokenMaestro")}
base["CodMaestro"] = "98272"
cands = [("csv", ",".join(ids)), ("json_ids", json.dumps(ids)), ("lista", ids)]
for nome, val in cands:
    e = dict(base); e["PermUsu"] = val
    corpo = "Dados=" + urllib.parse.quote(json.dumps({"TEmbedMaestro": e}, ensure_ascii=False)) + "&Menu=EmbedMaestro&App=Panel"
    print(nome, A.raw("PUT", "/EmbedMaestro", corpo)); time.sleep(2)
    d = A.um("/EmbedMaestro", "000005")["TEmbedMaestro"]
    pu = d.get("PermUsu") or "[]"
    try: n = len(json.loads(pu))
    except Exception: n = -1
    print("  lido:", n, "usuarios | maestro:", d.get("CodMaestro"), "| amostra:", pu[:160])
    if n == len(ids):
        print("FORMATO OK:", nome); break
