import sys, json
from dm_deploy import pull, backup, put, node_check
import spend_patch
apply = "--apply" in sys.argv
d, fluxo, token = pull("8197")
orig = json.loads(d["TMaestro"]["Fluxo"])
url = d["TMaestro"]["Token"]
assert "?token=iagentics.8197." in url
spend_patch.add_case(fluxo)
by = {b["name"]: b for b in fluxo["config"]}
compile(by["PARSE_ListarPedidos"]["jsonata"].split("\n", 1)[1], "PARSE_ListarPedidos", "exec")
by["PARSE_Page_Html"]["jsonata"] = spend_patch.patch_page(by["PARSE_Page_Html"]["jsonata"], url)
node_check(by["PARSE_Page_Html"]["jsonata"], "spend")
print("alterados/novos:", [x["name"] for x in fluxo["config"] if x["name"] not in [o["name"] for o in orig["config"]] or x != next(o for o in orig["config"] if o["name"] == x["name"])])
if apply:
    bk = backup("8197", d, "REV-SPEND")
    n = put("8197", fluxo, token)
    d2, f2, _ = pull("8197", token)
    assert "CASE_ListarPedidos" in f2["tree"]
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))
