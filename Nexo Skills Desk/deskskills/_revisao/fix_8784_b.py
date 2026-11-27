import sys, json
from dm_deploy import pull, backup, put, node_check

apply = "--apply" in sys.argv
d, fluxo, token = pull("8784")
orig = json.loads(d["TMaestro"]["Fluxo"])
by = {b["name"]: b for b in fluxo["config"]}
h = by["PARSE_Page_Html"]["jsonata"]
a = "if(NXV==='aprovacoes'||!D.categorias_sem_comprador.length){box.style.display='none';return}"
assert h.count(a) == 1
h = h.replace(a, "if((NXV&&NXV!=='admin')||!D.categorias_sem_comprador.length){box.style.display='none';return}")
node_check(h, "8784fix")
by["PARSE_Page_Html"]["jsonata"] = h
m = by["PARSE_MiaHome"]["jsonata"]
a = 'primeiro = (alias or nome).split(" ")[0] if (alias or nome) else ""'
assert m.count(a) == 1
m = m.replace(a, 'primeiro = (nome or alias).split(" ")[0] if (nome or alias) else ""')
by["PARSE_MiaHome"]["jsonata"] = m
compile(m.split("\n", 1)[1], "mia", "exec")
difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
print("alterados:", difs)
if apply:
    bk = backup("8784", d, "REV-FIX2")
    n = put("8784", fluxo, token)
    d2, f2, _ = pull("8784", token)
    assert "(nome or alias).split" in {b["name"]: b for b in f2["config"]}["PARSE_MiaHome"]["jsonata"]
    print("DEPLOY OK", n)
