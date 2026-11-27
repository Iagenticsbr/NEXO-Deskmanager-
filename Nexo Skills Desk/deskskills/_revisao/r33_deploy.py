# -*- coding: utf-8 -*-
"""R32 deploy: aplica r33_patch.fn (R31 se faltar + Propostas antes de Mapa) no PARSE_Page_Html do RFQ Agent.
Uso: python r33_deploy.py hmg|iagentics [--apply]   (sem --apply = dry-run)
Backup antes do PUT em backups/R33-FORN-CAIXA-<prefixo>-<chave>-*; confere o bloco e a contagem de '+' depois."""
import os, sys, copy
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from r23_env import Amb
from dm_deploy import node_check
import r31_patch
from r33_patch import fn, MARCA as M33
CH = {"hmg": "8531", "iagentics": "8195"}
AMB = sys.argv[1]; APPLY = "--apply" in sys.argv
A = Amb(AMB); A.login(); ch = CH[AMB]
d, f = A.pull(ch)
assert d["TMaestro"]["Nome"] == "RFQ Agent", d["TMaestro"]["Nome"]
orig = copy.deepcopy(f)
b = next(x for x in f["config"] if x["name"] == "PARSE_Page_Html")
antes = b["jsonata"]
tinha_r31 = r31_patch.MARCA in antes
depois = fn(antes); b["jsonata"] = depois
node_check(depois, "r33_%s" % AMB)
difs = [x["name"] for x, o in zip(f["config"], orig["config"]) if x != o]
assert difs == ["PARSE_Page_Html"] and f["tree"] == orig["tree"] and f.get("constants") == orig.get("constants"), difs
mais = depois.count("+")
print("[%s %s] R31 ja estava: %s | %d -> %d bytes, '+' %d -> %d, node --check OK, so PARSE_Page_Html muda"
      % (A.prefixo, ch, tinha_r31, len(antes), len(depois), antes.count("+"), mais))
if not APPLY:
    print("dry-run"); sys.exit(0)
print("backup:", A.backup(ch, d, "R33-FORN-CAIXA"))
A.put_fluxo(ch, f)
d2, f2 = A.pull(ch)
b2 = next(x for x in f2["config"] if x["name"] == "PARSE_Page_Html")["jsonata"]
assert b2 == depois, "verificacao pos-PUT falhou"
assert b2.count("+") == mais
outros = [x["name"] for x, o in zip(f2["config"], orig["config"]) if x != o]
assert outros == ["PARSE_Page_Html"], outros
print("[%s %s] DEPLOY OK e conferido (bloco identico, '+' %d, demais blocos inalterados)" % (A.prefixo, ch, mais))

