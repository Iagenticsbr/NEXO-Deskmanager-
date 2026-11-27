"""IAG-40: adiciona frame 'minhas' (=8784, igual ao 'adm') ao CST_NX_FRAMES_B64 do 8238 e
redeploy do shell_v3.html com o novo item de menu. Uso: python iag40_deploy_shell.py [--apply]"""
import sys, json, base64
from dm_deploy import pull, backup, put, node_check

APPLY = "--apply" in sys.argv
CHAVE = "8238"

html = open("shell_v3.html", encoding="utf-8").read()
assert "id:'minhas'" in html, "shell_v3.html sem o item minhas"
assert html.count("{{") == 2, html.count("{{")

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}

# node --check do shell
node_check(html.replace("{{PARSE_MiniApp.nx_b64}}", "x").replace("{{PARSE_MiniApp.form_base64}}", "x"), "iag40shell")

# frame minhas = adm (8784)
const = next(c for c in fluxo["constants"] if c["key"] == "CST_NX_FRAMES_B64")
fr = json.loads(base64.b64decode(const["value"]).decode())
fr["minhas"] = fr["adm"]
const["value"] = base64.b64encode(json.dumps(fr, separators=(",", ":")).encode()).decode()
json.dump(fr, open("nx_frames.json", "w"))

by["PARSE_External_MiniApp"]["jsonata"] = html

difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
# constants change isn't a config block; check both
cst_dif = [c["key"] for c in fluxo["constants"] if c != next(o for o in orig["constants"] if o["key"] == c["key"])]
print("blocos alterados:", difs, "| consts:", cst_dif, "| frames:", sorted(fr))
assert set(difs) <= {"PARSE_External_MiniApp"}, difs
assert cst_dif == ["CST_NX_FRAMES_B64"], cst_dif

if not APPLY:
    print("DRY-RUN (use --apply)")
    sys.exit(0)

bk = backup(CHAVE, d, "IAG-40-8238-SHELL")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
f2c = {c["key"]: c["value"] for c in f2["constants"]}
assert "minhas" in json.loads(base64.b64decode(f2c["CST_NX_FRAMES_B64"]).decode()), "frame minhas nao gravou"
assert {b["name"]: b for b in f2["config"]}["PARSE_External_MiniApp"]["jsonata"] == html
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
