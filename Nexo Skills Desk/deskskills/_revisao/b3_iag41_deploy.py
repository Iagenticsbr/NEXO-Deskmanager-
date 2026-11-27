import sys
from dm_deploy import pull, backup, put
import b3_iag41_backend as BK

APPLY = "--apply" in sys.argv
TRUE = "BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
ACTIONS = [
    ("GerarTemplateEmail", BK.GERAR, {"ok": "", "erro": "", "assunto": "", "corpo": "", "fonte": "", "avisos_json": ""}),
    ("ValidarTemplateEmail", BK.VALIDAR, {"ok": "", "erro": "", "valido": "", "faltando_json": ""}),
]

d, fluxo, token = pull("8495")
names = {b["name"] for b in fluxo["config"]}
paths = fluxo["tree"].split(";")
added = []
for acao, src, rm in ACTIONS:
    if "PARSE_" + acao in names:
        next(b for b in fluxo["config"] if b["name"] == "PARSE_" + acao)["jsonata"] = src
        print("atualizado:", acao)
        continue
    compile(src.split("\n", 1)[1], "<%s>" % acao, "exec")
    fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
    fluxo["config"].append({"name": "PARSE_" + acao, "jsonata": src, "response_model": rm})
    paths.append("%s.CASE_%s" % (TRUE, acao))
    paths.append("%s.CASE_%s.PARSE_%s" % (TRUE, acao, acao))
    added.append(acao)
fluxo["tree"] = ";".join(paths)
print("adicionadas:", added, "| blocos:", len(fluxo["config"]))

if not APPLY:
    print("DRY-RUN (use --apply)")
    sys.exit(0)

backup("8495", d, "B3-8495-iag41")
n = put("8495", fluxo, token)
d2, f2, _ = pull("8495", token)
n2 = {b["name"] for b in f2["config"]}
for acao, src, rm in ACTIONS:
    assert ("PARSE_" + acao) in n2, "faltou %s" % acao
    assert next(b for b in f2["config"] if b["name"] == "PARSE_" + acao)["jsonata"] == src
print("DEPLOY 8495 OK (b64=%d). Acoes:" % n, [a[0] for a in ACTIONS])
