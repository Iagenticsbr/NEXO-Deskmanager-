import sys, json, base64, re
from dm_deploy import pull, backup, put, node_check
import shell_deploy
apply = "--apply" in sys.argv
secret = open("nx_secret.txt").read().strip()
MASTERS = "ronaldo.bueno@iagentics.com.br"
frames = json.load(open("nx_frames.json"))
frames_b64 = base64.b64encode(json.dumps(frames).encode()).decode()
shell = open("shell_new.html", encoding="utf-8").read()
assert shell.count("{{") == 2 and "{{PARSE_MiniApp.nx_b64}}" in shell and "{{PARSE_MiniApp.form_base64}}" in shell
assert "ue2pct2dnqdukbie6pcb" not in shell and "token=" not in shell, "token no HTML do shell!"
node_check(shell.replace("{{PARSE_MiniApp.nx_b64}}", "").replace("{{PARSE_MiniApp.form_base64}}", ""), "shell")
d, fluxo, token = pull("8238")
antes = len(json.dumps(fluxo))
shell_deploy.aplicar(fluxo, secret, MASTERS, frames_b64, shell)
ma = next(b for b in fluxo["config"] if b["name"] == "PARSE_MiniApp")
compile(ma["jsonata"].split("\n", 1)[1], "PARSE_MiniApp", "exec")
print("fluxo %d -> %d chars | python MiniApp compila OK | shell %d bytes" % (antes, len(json.dumps(fluxo)), len(shell)))
if apply:
    bk = backup("8238", d, "REV-SHELL")
    n = put("8238", fluxo, token)
    d2, f2, _ = pull("8238", token)
    b2 = {b["name"]: b for b in f2["config"]}
    assert "build_nx" in b2["PARSE_MiniApp"]["jsonata"] and "nx_b64" in b2["PARSE_External_MiniApp"]["jsonata"]
    assert all(c in [x["key"] for x in f2["constants"]] for c in ("CST_NX_SECRET", "CST_NX_MASTERS", "CST_NX_FRAMES_B64"))
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))
