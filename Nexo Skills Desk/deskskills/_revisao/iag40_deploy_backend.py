"""IAG-40 deploy backend (8784): adiciona ListarMinhasRequisicoes e EditarRC (guard 'qualquer').
Uso: python iag40_deploy_backend.py [--apply]"""
import sys, json
from dm_deploy import pull, backup, put
import guard
import iag40_backend as M

APPLY = "--apply" in sys.argv
CHAVE = "8784"

d, fluxo, token = pull(CHAVE)
orig = json.loads(d["TMaestro"]["Fluxo"])
nomes_antes = [b["name"] for b in fluxo["config"]]

base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
assert any(p.endswith("TRUE_Existe_Tipo_de_Acao") for p in fluxo["tree"].split(";")), "tree sem TRUE_Existe_Tipo_de_Acao"

ACOES = [
    ("ListarMinhasRequisicoes", M.LISTAR, {"ok": "", "erro": "", "requisicoes_json": ""}),
    ("EditarRC", M.EDITAR, {"ok": "", "erro": "", "mudancas_json": "", "aprovador_avisado": "", "duplicata_detectada": "", "duplicatas_json": ""}),
]
by = {b["name"]: b for b in fluxo["config"]}
paths = fluxo["tree"].split(";")
for acao, code, rm in ACOES:
    protegido = guard.proteger(code, "qualquer")
    compile(protegido.split("\n", 1)[1], acao, "exec")
    if "PARSE_" + acao in by:
        by["PARSE_" + acao]["jsonata"] = protegido
        print("atualizado PARSE_%s" % acao)
        continue
    fluxo["config"].append({"name": "CASE_" + acao, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
    fluxo["config"].append({"name": "PARSE_" + acao, "response_model": rm, "jsonata": protegido})
    paths.append(base + ".CASE_" + acao)
    paths.append(base + ".CASE_" + acao + ".PARSE_" + acao)
    print("adicionado CASE_%s + PARSE_%s" % (acao, acao))
fluxo["tree"] = ";".join(paths)

# trava: todos os blocos originais continuam presentes
nomes_depois = [b["name"] for b in fluxo["config"]]
assert set(nomes_antes) <= set(nomes_depois), "perdeu blocos!"
print("blocos: %d -> %d" % (len(nomes_antes), len(nomes_depois)))

if not APPLY:
    print("DRY-RUN (use --apply)")
    sys.exit(0)

bk = backup(CHAVE, d, "IAG-40-8784-BACK")
n = put(CHAVE, fluxo, token)
d2, f2, _ = pull(CHAVE, token)
b2 = {b["name"]: b for b in f2["config"]}
assert "PARSE_ListarMinhasRequisicoes" in b2 and "PARSE_EditarRC" in b2, "acoes nao gravaram"
assert "_nx_guard" in b2["PARSE_ListarMinhasRequisicoes"]["jsonata"], "guard ausente"
print("DEPLOY OK b64=%d backup=%s" % (n, bk))
