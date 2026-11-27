import sys, json, base64
from dm_deploy import pull, backup, put, node_check

apply = "--apply" in sys.argv
html = open("shell_v3.html", encoding="utf-8").read()
html = html.replace(".hero,.topbar .crumb+*{display:none!important}", ".hero{display:none!important}")
open("shell_v3.html", "w", encoding="utf-8").write(html)
assert html.count("{{") == 2, html.count("{{")
d, fluxo, token = pull("8238")
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
node_check(html.replace("{{PARSE_MiniApp.nx_b64}}", "x").replace("{{PARSE_MiniApp.form_base64}}", "x"), "shellv3")
by["PARSE_External_MiniApp"]["jsonata"] = html
ma = by["PARSE_MiniApp"]["jsonata"]
old = '"torre": "master"}'
if '"mia": "solicitante"' not in ma:
    assert ma.count(old) == 1
    ma = ma.replace(old, '"torre": "master", "mia": "solicitante"}')
    compile(ma.split("\n", 1)[1] if ma.startswith("#python") else ma, "miniapp", "exec")
    by["PARSE_MiniApp"]["jsonata"] = ma
const = next(c for c in fluxo["constants"] if c["key"] == "CST_NX_FRAMES_B64")
fr = json.loads(base64.b64decode(const["value"]).decode())
fr["mia"] = fr["adm"]
const["value"] = base64.b64encode(json.dumps(fr, separators=(",", ":")).encode()).decode()
json.dump({k: v for k, v in fr.items()}, open("nx_frames.json", "w"))
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
print("blocos alterados:", difs, "| shell bytes", len(html), "| frames", sorted(fr))
if apply:
    bk = backup("8238", d, "REV-SHELL3")
    n = put("8238", fluxo, token)
    d2, f2, _ = pull("8238", token)
    assert {b["name"]: b for b in f2["config"]}["PARSE_External_MiniApp"]["jsonata"] == html
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))
