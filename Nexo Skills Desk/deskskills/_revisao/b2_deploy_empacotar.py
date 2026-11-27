import sys, json
from dm_deploy import pull, backup, put, bloco

APPLY = "--apply" in sys.argv
NEW = open("b2_empacotar_new.txt", encoding="utf-8").read()
compile(NEW.split("\n", 1)[1], "<EmpacotarOC>", "exec")

d, fluxo, token = pull("8495")
orig = json.loads(d["TMaestro"]["Fluxo"])
b = bloco(fluxo, "PARSE_EmpacotarOC")
antes = b["jsonata"]
assert NEW != antes, "igual ao atual"
b["jsonata"] = NEW
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
assert difs == ["PARSE_EmpacotarOC"], difs
print("so o bloco PARSE_EmpacotarOC muda: %d -> %d" % (len(antes), len(NEW)))
if not APPLY:
    print("DRY-RUN"); sys.exit(0)
backup("8495", d, "B2-8495-empacotarOC")
n = put("8495", fluxo, token)
d2, f2, _ = pull("8495", token)
assert bloco(f2, "PARSE_EmpacotarOC")["jsonata"] == NEW, "verificacao pos-PUT falhou"
print("DEPLOY 8495 EmpacotarOC OK (b64=%d)" % n)
