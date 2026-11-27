# -*- coding: utf-8 -*-
"""R18 deploy (dry-run por padrao; --apply grava). Ordem: 8451 -> 8784 -> 8238 -> 8195.
  8451: 4 blocos de busca reescritos + Provisionar (descricao obrigatoria ao criar fornecedor novo)
  8784: Listar/Importar (descricao) + acao nova AtualizarDescricaoFornecedor + tela da Base de fornecedores
  8238: PARSE_App (process_supplier exige descricao) + formulario de RC (campo no cadastro de fornecedor)
  8195: tela (busca/convite com descricao; categoria da RFQ na sugestao)
Backup antes de cada PUT; verifica que SO o esperado mudou."""
import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from dm_deploy import pull, backup, put, node_check
import _lzss
import r18_8451_busca as B
import r18_patches as P

APPLY = "--apply" in sys.argv
ONLY = [a for a in sys.argv[1:] if a in ("8451", "8784", "8238", "8195")] or ["8451", "8784", "8238", "8195"]


def finalizar(chave, tag, d, fluxo, token, esperado, checagens, novos=()):
    orig = json.loads(d["TMaestro"]["Fluxo"])
    ob = {b["name"]: b for b in orig["config"]}
    alt = sorted(b["name"] for b in fluxo["config"] if b["name"] in ob and b != ob[b["name"]])
    nv = sorted(b["name"] for b in fluxo["config"] if b["name"] not in ob)
    assert alt == sorted(esperado), "blocos alterados inesperados: %s" % alt
    assert nv == sorted(novos), "blocos novos inesperados: %s" % nv
    oc = {c["key"]: c for c in orig["constants"]}
    print("[%s] alterados: %s | novos: %s" % (chave, alt, nv))
    if not APPLY:
        return
    bk = backup(chave, d, tag)
    n = put(chave, fluxo, token)
    d2, f2, _ = pull(chave, token)
    b2 = {b["name"]: b for b in f2["config"]}
    for nome, b in ob.items():
        if nome not in esperado:
            assert b2.get(nome) == b, "bloco alterado indevidamente: " + nome
    for nome, cod in checagens.items():
        assert b2[nome]["jsonata"] == cod, "nao gravou: " + nome
    print("[%s] DEPLOY OK b64=%d backup=%s" % (chave, n, bk))
    return f2


def d8451():
    d, fl, tk = pull("8451")
    by = {b["name"]: b for b in fl["config"]}
    ch = {}
    for n, c in B.BLOCOS.items():
        compile(c.split("\n", 1)[1], n, "exec"); c.encode("cp1252")
        by[n]["jsonata"] = c
        by[n]["response_model"] = B.MODELS[n]
        ch[n] = c
    prov = B.patch_provisionar(by["PARSE_Provisionar_Fornecedor"]["jsonata"])
    compile(prov.split("\n", 1)[1], "prov", "exec"); prov.encode("cp1252")
    by["PARSE_Provisionar_Fornecedor"]["jsonata"] = prov
    ch["PARSE_Provisionar_Fornecedor"] = prov
    finalizar("8451", "R18-BUSCA-FORN-8451", d, fl, tk, list(ch), ch)


def d8784():
    d, fl, tk = pull("8784")
    by = {b["name"]: b for b in fl["config"]}
    lst = P.patch_listar(by["PARSE_ListarFornecedores"]["jsonata"])
    imp = P.patch_importar(by["PARSE_ImportarFornecedores"]["jsonata"])
    pg = P.patch_pagina_8784(by["PARSE_Page_Html"]["jsonata"])
    node_check(pg, "8784forn")
    for n, c in (("lst", lst), ("imp", imp), ("atual", P.ATUALIZAR)):
        compile(c.split("\n", 1)[1], n, "exec"); c.encode("cp1252")
    by["PARSE_ListarFornecedores"]["jsonata"] = lst
    by["PARSE_ImportarFornecedores"]["jsonata"] = imp
    by["PARSE_ImportarFornecedores"]["response_model"] = {"ok": "", "erro": "", "criados": "", "existentes": "", "atualizados": "", "invalidos_json": ""}
    by["PARSE_Page_Html"]["jsonata"] = pg
    base = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    paths = fl["tree"].rstrip(";").split(";")
    assert (base + ".CASE_ImportarFornecedores") in paths
    assert "PARSE_AtualizarDescricaoFornecedor" not in by
    fl["config"].append({"name": "CASE_AtualizarDescricaoFornecedor", "statement": '{{BEGIN_init.acao}}="AtualizarDescricaoFornecedor"'})
    fl["config"].append({"name": "PARSE_AtualizarDescricaoFornecedor", "response_model": {"ok": "", "erro": "", "descricao": ""}, "jsonata": P.ATUALIZAR})
    paths += [base + ".CASE_AtualizarDescricaoFornecedor", base + ".CASE_AtualizarDescricaoFornecedor.PARSE_AtualizarDescricaoFornecedor"]
    fl["tree"] = ";".join(paths) + (";" if fl["tree"].endswith(";") else "")
    ch = {"PARSE_ListarFornecedores": lst, "PARSE_ImportarFornecedores": imp, "PARSE_Page_Html": pg, "PARSE_AtualizarDescricaoFornecedor": P.ATUALIZAR}
    finalizar("8784", "R18-DESC-FORN-8784", d, fl, tk, ["PARSE_ListarFornecedores", "PARSE_ImportarFornecedores", "PARSE_Page_Html"], ch, novos=["CASE_AtualizarDescricaoFornecedor", "PARSE_AtualizarDescricaoFornecedor"])


def d8238():
    d, fl, tk = pull("8238")
    by = {b["name"]: b for b in fl["config"]}
    app = P.patch_parse_app(by["PARSE_App"]["jsonata"])
    compile(app.split("\n", 1)[1] if app.startswith("#python") else app, "app", "exec")
    by["PARSE_App"]["jsonata"] = app
    form_src = open("r10_form_v2.html", encoding="utf-8").read()
    if "descricao_fornecedor" in form_src:
        form = form_src
    else:
        form = P.patch_form(form_src)
        open("r10_form_v2.html", "w", encoding="utf-8").write(form)
    node_check(form.replace("__MAESTRO_URL_JSON__", '""').replace("__CONTEXT_TOKEN_JSON__", '""').replace("__CATEGORIES_JSON__", "[]"), "formv2b")
    b64 = _lzss.compress(form)
    assert _lzss.decode_template(b64) == form, "round-trip LZSS falhou"
    const = next(c for c in fl["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
    const["value"] = b64
    orig = json.loads(d["TMaestro"]["Fluxo"])
    oc = {c["key"]: c for c in orig["constants"]}
    assert sorted(c["key"] for c in fl["constants"] if c != oc[c["key"]]) == ["CST_FORM_TEMPLATE_LZSS"]
    f2 = finalizar("8238", "R18-DESC-FORN-8238", d, fl, tk, ["PARSE_App"], {"PARSE_App": app})
    if APPLY and f2:
        c2 = next(c for c in f2["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
        assert _lzss.decode_template(c2["value"]) == form, "formulario nao gravou"
        print("[8238] formulario gravado e confirmado")


def d8195():
    d, fl, tk = pull("8195")
    by = {b["name"]: b for b in fl["config"]}
    pg = P.patch_pagina_8195(by["PARSE_Page_Html"]["jsonata"])
    node_check(pg, "8195forn")
    by["PARSE_Page_Html"]["jsonata"] = pg
    finalizar("8195", "R18-BUSCA-FORN-8195", d, fl, tk, ["PARSE_Page_Html"], {"PARSE_Page_Html": pg})


if "8451" in ONLY: d8451()
if "8784" in ONLY: d8784()
if "8238" in ONLY: d8238()
if "8195" in ONLY: d8195()
if not APPLY:
    print("DRY-RUN ok (use --apply)")
