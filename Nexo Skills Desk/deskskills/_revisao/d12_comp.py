import sys, json, glob, copy
from dm_deploy import pull, backup, put
import guard, comp_backend
apply = "--apply" in sys.argv
secret = open("nx_secret.txt").read().strip()
bkp = sorted(glob.glob("backups/REV-8784-ACESSOS-8784-*/maestro-8784-pre.json"))[-1]
base = json.loads(json.load(open(bkp, encoding="utf-8"))["TMaestro"]["Fluxo"])
bb = {b["name"]: b for b in base["config"]}
bb["PARSE_SalvarComprador"]["jsonata"] = comp_backend.SALVAR
bb["PARSE_RemoverComprador"]["jsonata"] = comp_backend.REMOVER
lst_novo = comp_backend.listar_patch(bb["PARSE_ListarCompradoresConfig"]["jsonata"])
d, fluxo, token = pull("8784")
guard.aplicar(fluxo, base, secret, "ronaldo.bueno@iagentics.com.br")
by = {b["name"]: b for b in fluxo["config"]}
by["PARSE_ListarCompradoresConfig"]["jsonata"] = lst_novo
for b in fluxo["config"]:
    if b["name"].startswith("PARSE_") and b.get("jsonata", "").startswith("#python"):
        compile(b["jsonata"].split("\n", 1)[1], b["name"], "exec")
print("python compila OK")
if apply:
    bk = backup("8784", d, "REV-COMP")
    n = put("8784", fluxo, token)
    d2, f2, _ = pull("8784", token)
    assert "_ler_comp" in next(b for b in f2["config"] if b["name"] == "PARSE_SalvarComprador")["jsonata"]
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))
