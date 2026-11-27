import sys, json, os, glob
from dm_deploy import pull, backup, put
import guard
apply = "--apply" in sys.argv
secret = open("nx_secret.txt").read().strip()
MASTERS = "ronaldo.bueno@iagentics.com.br"
# base pre-guard: backup REV-PERFIS mais recente (sem guard)
bkp = sorted(glob.glob("backups/REV-8784-ACESSOS-8784-*/maestro-8784-pre.json"))[-1]
base = json.loads(json.load(open(bkp, encoding="utf-8"))["TMaestro"]["Fluxo"])
d, fluxo, token = pull("8784")
guard.aplicar(fluxo, base, secret, MASTERS)
for b in fluxo["config"]:
    if b["name"].startswith("PARSE_") and b.get("jsonata", "").startswith("#python"):
        compile(b["jsonata"].split("\n", 1)[1], b["name"], "exec")
print("python compila OK")
if apply:
    bk = backup("8784", d, "REV-GUARD2")
    n = put("8784", fluxo, token)
    d2, f2, _ = pull("8784", token)
    assert "_nx_guard" in next(b for b in f2["config"] if b["name"] == "PARSE_SalvarPerfil")["jsonata"]
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))
