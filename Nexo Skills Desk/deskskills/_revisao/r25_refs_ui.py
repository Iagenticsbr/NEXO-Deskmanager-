# -*- coding: utf-8 -*-
"""R25 (SO LEITURA): alguem chama o Nexo_RFQ_Agent_UI? procura o token dele em todos os Maestros/embeds do ambiente."""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from r23_env import Amb
A = Amb(sys.argv[1]); A.login()
L = A.lista("/Maestro")
alvo = [m for m in L if m.get("Nome") == "Nexo_RFQ_Agent_UI"][0]
d, _ = A.pull(alvo["Chave"])
tok = d["TMaestro"]["Token"].split("token=")[1].split("&")[0]
tid = tok.split(".")[2] if tok.count(".") >= 2 else tok
print("alvo", alvo["Chave"], "| token id", tok.split(".")[1] if "." in tok else "?")
achou = 0
for m in L:
    if str(m["Chave"]) == str(alvo["Chave"]):
        continue
    dm, fm = A.pull(m["Chave"])
    s = json.dumps(dm, ensure_ascii=False)
    if tid in s or ("." + str(alvo["Chave"]) + ".") in s:
        achou += 1; print("  REFERENCIA em", m["Chave"], m.get("Nome"))
for e in A.lista("/EmbedMaestro", "Titulo"):
    de = A.um("/EmbedMaestro", e.get("Chave"))
    if str(alvo["Chave"]) in json.dumps(de):
        achou += 1; print("  REFERENCIA no embed", e.get("Chave"), e.get("Titulo"))
print("referencias:", achou)
