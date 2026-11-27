import sys, json
from dm_deploy import pull, backup, put, node_check
import perfis_backend
apply = "--apply" in sys.argv
d, fluxo, token = pull("8784")
orig = json.loads(d["TMaestro"]["Fluxo"])
perfis_backend.add_cases(fluxo)
for b in fluxo["config"]:
    if b["name"] in ("PARSE_ListarPerfis", "PARSE_SalvarPerfil"):
        code = b["jsonata"].split("\n", 1)[1]
        compile(code, b["name"], "exec")
        assert "{{" not in b["jsonata"]
print("blocos:", len(orig["config"]), "->", len(fluxo["config"]), "| python compila OK")
if apply:
    bk = backup("8784", d, "REV-PERFIS")
    n = put("8784", fluxo, token)
    d2, f2, _ = pull("8784", token)
    assert any(b["name"] == "CASE_SalvarPerfil" for b in f2["config"]) and "CASE_SalvarPerfil" in f2["tree"]
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))
