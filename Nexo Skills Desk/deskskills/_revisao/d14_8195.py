import sys, json
from dm_deploy import pull, backup, put, node_check
import patches8
apply = "--apply" in sys.argv
d, fluxo, token = pull("8195")
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
for nome in ("PARSE_Listar", "PARSE_Dossie"):
    by[nome]["jsonata"] = patches8.patch_back_estrito(by[nome]["jsonata"])
    compile(by[nome]["jsonata"].split("\n", 1)[1], nome, "exec")
by["PARSE_Page_Html"]["jsonata"] = patches8.patch_front_dossie(by["PARSE_Page_Html"]["jsonata"])
node_check(by["PARSE_Page_Html"]["jsonata"], "8195strict")
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
print("blocos alterados:", difs)
if apply:
    bk = backup("8195", d, "REV-8195-STRICT")
    n = put("8195", fluxo, token)
    d2, f2, _ = pull("8195", token)
    assert "nxQ()" in next(b for b in f2["config"] if b["name"] == "PARSE_Page_Html")["jsonata"]
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))
