"""Redeploy somente do shell_v3.html (PARSE_External_MiniApp do 8238). Frame 'minhas' ja existe.
Uso: python iag30_deploy_shell_only.py [--apply]"""
import sys, json, base64
from dm_deploy import pull, backup, put, node_check

APPLY = "--apply" in sys.argv
html = open("shell_v3.html", encoding="utf-8").read()
assert "id:'centros'" in html and "id:'minhas'" in html
assert html.count("{{") == 2
node_check(html.replace("{{PARSE_MiniApp.nx_b64}}", "x").replace("{{PARSE_MiniApp.form_base64}}", "x"), "iag30shellonly")

d, fluxo, token = pull("8238")
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
# garante que o frame minhas existe
const = next(c for c in fluxo["constants"] if c["key"] == "CST_NX_FRAMES_B64")
fr = json.loads(base64.b64decode(const["value"]).decode())
assert "minhas" in fr, "frame minhas ausente -- rode iag40_deploy_shell.py primeiro"
by["PARSE_External_MiniApp"]["jsonata"] = html
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
assert difs == ["PARSE_External_MiniApp"], difs
print("shell %d bytes | difs=%s" % (len(html), difs))
if not APPLY:
    print("DRY-RUN")
    sys.exit(0)
bk = backup("8238", d, "IAG-30-SHELL-ONLY")
n = put("8238", fluxo, token)
d2, f2, _ = pull("8238", token)
assert "id:'centros'" in {b["name"]: b for b in f2["config"]}["PARSE_External_MiniApp"]["jsonata"]
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
