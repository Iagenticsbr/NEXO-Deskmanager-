import sys, json
from dm_deploy import pull, backup, put
import b2_backend_8495 as BK

APPLY = "--apply" in sys.argv

ACTIONS = [
    ("MapaMatriz", BK.MAPA_MATRIZ, {"ok": "", "erro": "", "matriz_json": ""}),
    ("GetSelecao", BK.GET_SELECAO, {"ok": "", "erro": "", "selecao_json": ""}),
    ("SalvarSelecao", BK.SALVAR_SELECAO, {"ok": "", "erro": "", "estado": "", "total_geral": "", "total_por_fornecedor": "", "min_nao_atingido": ""}),
    ("SolicitarAjustePreco", BK.SOLICITAR_AJUSTE, {"ok": "", "erro": "", "email_enviado": "", "email_erro": "", "fornecedor": "", "preco_original": "", "preco_negociado": "", "economia": "", "status_proposta": ""}),
]

d, fluxo, token = pull("8495")
names = {b["name"] for b in fluxo["config"]}
TRUE = "BEGIN_init.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
paths = [p for p in fluxo["tree"].split(";")]

added = []
for acao, src, rmodel in ACTIONS:
    cs, ps = "CASE_" + acao, "PARSE_" + acao
    if ps in names:
        print("JA EXISTE, pulando:", ps)
        continue
    # compile check
    compile(src.split("\n", 1)[1], "<%s>" % acao, "exec")
    fluxo["config"].append({"name": cs, "statement": '{{BEGIN_init.acao}}="%s"' % acao})
    fluxo["config"].append({"name": ps, "jsonata": src, "response_model": rmodel})
    paths.append("%s.%s" % (TRUE, cs))
    paths.append("%s.%s.%s" % (TRUE, cs, ps))
    added.append(acao)

fluxo["tree"] = ";".join(paths)
print("Acoes a adicionar:", added)
print("Novo total de blocos:", len(fluxo["config"]), "| paths:", len(paths))

if not APPLY:
    print("DRY-RUN (use --apply). Nada gravado.")
    sys.exit(0)

backup("8495", d, "B2-8495-mapasel")
n = put("8495", fluxo, token)
d2, f2, _ = pull("8495", token)
n2 = {b["name"] for b in f2["config"]}
for acao in added:
    assert ("PARSE_" + acao) in n2 and ("CASE_" + acao) in n2, "faltou %s apos PUT" % acao
    pb = next(b for b in f2["config"] if b["name"] == "PARSE_" + acao)
    assert pb["jsonata"] == dict((b["name"], b) for b in fluxo["config"])["PARSE_" + acao]["jsonata"], "jsonata divergiu %s" % acao
    tp = "%s.CASE_%s.PARSE_%s" % (TRUE, acao, acao)
    assert tp in f2["tree"], "tree sem %s" % tp
print("DEPLOY 8495 OK (b64=%d), acoes verificadas:" % n, added)
