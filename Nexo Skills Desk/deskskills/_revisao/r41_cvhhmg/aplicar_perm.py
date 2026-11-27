# -*- coding: utf-8 -*-
"""cvhhmg: restringe o embed 000005 (Solicitacao de Compras - Portal / NEXO) aos 38 solicitantes da planilha.
Faz backup antes. Uso: python aplicar_perm.py [--apply] | --restore <arquivo_backup>"""
import sys, os, json, time, urllib.parse
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
AQUI = os.path.dirname(os.path.abspath(__file__))
EMB = "000005"
A = Amb("cvhhmg"); A.login()

def ler():
    return A.um("/EmbedMaestro", EMB).get("TEmbedMaestro") or {}

def gravar(e):
    corpo = "Dados=" + urllib.parse.quote(json.dumps({"TEmbedMaestro": e}, ensure_ascii=False)) + "&Menu=EmbedMaestro&App=Panel"
    return A.raw("PUT", "/EmbedMaestro", corpo)

if "--restore" in sys.argv:
    e = json.load(open(sys.argv[sys.argv.index("--restore") + 1], encoding="utf-8"))
    print(gravar(e)); print("PermUsu agora:", ler().get("PermUsu")); raise SystemExit

atual = ler()
ts = time.strftime("%Y%m%dT%H%M%S")
bk = os.path.join(AQUI, "backup-embed-%s-%s.json" % (EMB, ts))
json.dump(atual, open(bk, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("backup:", bk)
pessoas = json.load(open(os.path.join(AQUI, "sonda2.json"), encoding="utf-8"))["pessoas"]
perm = []
for p in pessoas:
    h = p["achados"][0]
    perm.append({str(h["Chave"]): p["nome"]})
assert len(perm) == 38, len(perm)
novo = dict(atual)
novo["PermUsu"] = json.dumps(perm, ensure_ascii=False)
print("vai gravar PermUsu com", len(perm), "usuarios; exemplo:", novo["PermUsu"][:120])
if "--apply" not in sys.argv:
    print("DRY-RUN"); raise SystemExit
print("PUT:", gravar(novo))
time.sleep(2)
depois = ler()
print("PermUsu lido de volta:", str(depois.get("PermUsu"))[:300])
ids = set()
try:
    for x in json.loads(depois.get("PermUsu") or "[]"):
        ids.update(x.keys())
except Exception as ex:
    print("parse falhou", ex)
print("usuarios no embed:", len(ids), "| outros campos iguais:", all(depois.get(k) == atual.get(k) for k in atual if k != "PermUsu"))
