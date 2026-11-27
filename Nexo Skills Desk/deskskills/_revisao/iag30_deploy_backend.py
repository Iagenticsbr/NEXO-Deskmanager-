"""IAG-30 deploy backend (8784): ImportarCentrosCusto (master) + ListarCentrosCusto (qualquer).
Uso: python iag30_deploy_backend.py [--apply]"""
import sys, json
from dm_deploy import pull, backup, put
import guard
import iag30_backend as M

APPLY = "--apply" in sys.argv
CHAVE = "8784"

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
nomes_antes = [b["name"] for b in fluxo["config"]]
base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"

ACOES = [
    ("ImportarCentrosCusto", M.IMPORTAR, "master", {"ok": "", "erro": "", "criados": "", "invalidos_json": "", "versao": ""}),
    ("ListarCentrosCusto", M.LISTAR, "qualquer", {"ok": "", "erro": "", "centros_json": "", "arvore_json": "", "versao": "", "tem_hierarquia": ""}),
]
by = {b["name"]: b for b in fluxo["config"]}
paths = fluxo["tree"].split(";")
for acao, code, nivel, rm in ACOES:
    protegido = guard.proteger(code, nivel)
    compile(protegido.split("\n", 1)[1], acao, "exec")
    if "PARSE_" + acao in by:
        by["PARSE_" + acao]["jsonata"] = protegido
        print("atualizado PARSE_%s" % acao)
        continue
    fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
    fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": protegido})
    paths.append(base + ".CASE_" + acao)
    paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
    print("adicionado CASE_%s + PARSE_%s (%s)" % (acao, acao, nivel))
fluxo["tree"] = ";".join(paths)

nomes_depois = [b["name"] for b in fluxo["config"]]
assert set(nomes_antes) <= set(nomes_depois)
print("blocos: %d -> %d" % (len(nomes_antes), len(nomes_depois)))

if not APPLY:
    print("DRY-RUN")
    sys.exit(0)

bk = backup(CHAVE, d, "IAG-30-8784-BACK")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
b2 = {b["name"]: b for b in f2["config"]}
assert "PARSE_ImportarCentrosCusto" in b2 and "PARSE_ListarCentrosCusto" in b2
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
