# -*- coding: utf-8 -*-
"""R29: apaga o Maestro orfao Nexo_RFQ_Agent_UI (iagentics 8731, hmg 8544) com backup completo antes.
Rechecagem antes de apagar: nome confere, 0 referencias em Maestros/embeds, sem execucao desde 29/09.
Uso: python r29_apagar_8731.py iagentics|hmg [--apply]"""
import os, sys, json, urllib.parse
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from r23_env import Amb
AMB = sys.argv[1]; APPLY = "--apply" in sys.argv
NOME = "Nexo_RFQ_Agent_UI"
A = Amb(AMB); A.login()
L = A.lista("/Maestro")
alvo = [m for m in L if m.get("Nome") == NOME]
if not alvo:
    print("[%s] %s nao existe (ja apagado)" % (A.prefixo, NOME)); sys.exit(0)
assert len(alvo) == 1, alvo
ch = str(alvo[0]["Chave"]); d, f = A.pull(ch)
assert d["TMaestro"]["Nome"] == NOME
refs = []
for m in L:
    if str(m["Chave"]) == ch:
        continue
    dm, _ = A.pull(m["Chave"])
    if (".%s." % ch) in json.dumps(dm, ensure_ascii=False):
        refs.append("%s %s" % (m["Chave"], m.get("Nome")))
for e in A.lista("/EmbedMaestro", "Titulo"):
    de = A.um("/EmbedMaestro", e.get("Chave"))
    cod = str((de.get("TEmbedMaestro") or {}).get("CodMaestro") or "")
    if ('"%s"' % ch) in cod or ('"%s"' % ch.zfill(6)) in cod:
        refs.append("embed %s" % e.get("Chave"))
c, t = A.raw("POST", "/Logs/lista", "Chave=%s&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel" % ch)
lg = json.loads(t); ult = (lg.get("root") or [{}])[0]
print("[%s] %s %s | blocos %d | execucoes %s | ultima %s %s | referencias: %s" % (A.prefixo, ch, NOME, len(f.get("config") or []), lg.get("total"), ult.get("Data"), ult.get("Hora"), refs or "nenhuma"))
assert not refs, "ha referencias: NAO apagar"
if not APPLY:
    print("dry-run"); sys.exit(0)
print("backup:", A.backup(ch, d, "R29-APAGAR-ORFAO"))
c, t = A.raw("DELETE", "/Maestro", {"Dados": json.dumps({"Chave": ch})})
print("DELETE ->", c, t[:120])
sobrou = [m for m in A.lista("/Maestro") if str(m["Chave"]) == ch or m.get("Nome") == NOME]
assert not sobrou, "Maestro ainda listado: %r" % sobrou
print("[%s] %s apagado e conferido (nao aparece mais em /Maestro/lista)" % (A.prefixo, ch))
