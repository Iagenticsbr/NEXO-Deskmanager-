import sys
from dm_deploy import pull, backup, put
import b3_iag177_backend as BK

APPLY = "--apply" in sys.argv
TRUE = "BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
RMODEL = {"ok": "", "erro": "", "enviados": "", "ja_notificados": "", "modo": "", "detalhe_json": "", "aprovacao_pendente": ""}

d, fluxo, token = pull("8495")
names = {b["name"] for b in fluxo["config"]}
acao = "NotificarResultado"
if "PARSE_" + acao in names:
    print("JA EXISTE PARSE_%s — atualizando jsonata" % acao)
    next(b for b in fluxo["config"] if b["name"] == "PARSE_" + acao)["jsonata"] = BK.NOTIFICAR
else:
    compile(BK.NOTIFICAR.split("\n", 1)[1], "<%s>" % acao, "exec")
    fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
    fluxo["config"].append({"name": "PARSE_" + acao, "jsonata": BK.NOTIFICAR, "response_model": RMODEL})
    paths = fluxo["tree"].split(";")
    paths.append("%s.CASE_%s" % (TRUE, acao))
    paths.append("%s.CASE_%s.PARSE_%s" % (TRUE, acao, acao))
    fluxo["tree"] = ";".join(paths)
print("blocos:", len(fluxo["config"]), "| paths:", len(fluxo["tree"].split(";")))

if not APPLY:
    print("DRY-RUN (use --apply)")
    sys.exit(0)

backup("8495", d, "B3-8495-iag177")
n = put("8495", fluxo, token)
d2, f2, _ = pull("8495", token)
n2 = {b["name"] for b in f2["config"]}
assert "PARSE_NotificarResultado" in n2 and "CASE_NotificarResultado" in n2, "faltou apos PUT"
assert next(b for b in f2["config"] if b["name"] == "PARSE_NotificarResultado")["jsonata"] == BK.NOTIFICAR
assert "%s.CASE_%s.PARSE_%s" % (TRUE, acao, acao) in f2["tree"]
print("DEPLOY 8495 OK (b64=%d). NotificarResultado verificado." % n)
