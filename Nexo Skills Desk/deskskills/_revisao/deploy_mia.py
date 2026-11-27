import sys, json
from dm_deploy import pull, backup, put
import mia_backend

apply = "--apply" in sys.argv
d, fluxo, token = pull("8784")
orig = json.loads(d["TMaestro"]["Fluxo"])
fluxo = mia_backend.add_cases(fluxo)
for b in fluxo["config"]:
    if b["name"] == "PARSE_MiaHome":
        compile(b["jsonata"].split("\n", 1)[1], "MiaHome", "exec")
        print("MiaHome bytes:", len(b["jsonata"]))
difs = [x["name"] for x in fluxo["config"] if x["name"] not in [o["name"] for o in orig["config"]] or x != next(o for o in orig["config"] if o["name"] == x["name"])]
print("blocos alterados/novos:", difs)
if apply:
    bk = backup("8784", d, "REV-MIA")
    n = put("8784", fluxo, token)
    d2, f2, _ = pull("8784", token)
    assert "PARSE_MiaHome" in [b["name"] for b in f2["config"]]
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))
