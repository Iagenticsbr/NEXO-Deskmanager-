# -*- coding: utf-8 -*-
"""R15b: MiaAgente devolve ok=N (erro 'ia_indisponivel') quando a IA falha e nenhuma regra casa -> a casca usa o plano B (MiaHome). So o bloco PARSE_MiaAgente muda."""
import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from dm_deploy import pull, backup, put
import r8_agent_backend as r8
APPLY = "--apply" in sys.argv
d, fl, tk = pull("8784")
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fl["config"]}
compile(r8.AGENTE.split("\n", 1)[1], "agente", "exec"); r8.AGENTE.encode("cp1252")
by["PARSE_MiaAgente"]["jsonata"] = r8.AGENTE
ob = {b["name"]: b for b in orig["config"]}
alt = sorted(b["name"] for b in fl["config"] if b != ob.get(b["name"]))
assert alt == ["PARSE_MiaAgente"], alt
print("blocos alterados:", alt)
if APPLY:
    bk = backup("8784", d, "R15B-AGENTE-8784")
    n = put("8784", fl, tk)
    d2, f2, _ = pull("8784", tk)
    b2 = {b["name"]: b for b in f2["config"]}
    assert b2["PARSE_MiaAgente"]["jsonata"] == r8.AGENTE
    for nome, b in ob.items():
        if nome != "PARSE_MiaAgente":
            assert b2.get(nome) == b, nome
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))
