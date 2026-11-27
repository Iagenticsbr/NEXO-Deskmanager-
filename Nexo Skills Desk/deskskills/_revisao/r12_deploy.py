# -*- coding: utf-8 -*-
"""Deploy R12 (dry-run por padrao; --apply grava). Ordem: 8784 (backend) -> 8238 (casca + formulario).
  8784: PARSE_MiaComando atualizado (comandos novos) + acao nova MiaAgente (CASE/PARSE). Nenhum outro bloco muda.
  8238: PARSE_External_MiniApp (casca v4) + CST_FORM_TEMPLATE_LZSS (formulario v2). Nenhum outro bloco/constante muda.
Backup antes de cada PUT; verificacao pos-PUT (conteudo identico + so o esperado mudou)."""
import sys, json, os
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from dm_deploy import pull, backup, put, node_check
import _lzss
import r5_comandos_backend as r5
import r8_agent_backend as r8
import r9_build_shell as bs

APPLY = "--apply" in sys.argv
ONLY = [a for a in sys.argv[1:] if a in ("8784", "8238")] or ["8784", "8238"]
BASE = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"


def deploy_8784():
    d, fluxo, token = pull("8784")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    ob = {b["name"]: b for b in orig["config"]}
    by = {b["name"]: b for b in fluxo["config"]}
    assert "PARSE_MiaComando" in by and "PARSE_MiaAgente" not in by, "estado inesperado do 8784"
    for nome, code in (("MiaComando", r5.COMANDO2), ("MiaAgente", r8.AGENTE)):
        compile(code.split("\n", 1)[1], nome, "exec")
        code.encode("cp1252")
    by["PARSE_MiaComando"]["jsonata"] = r5.COMANDO2
    fluxo["config"].append({"name": "CASE_MiaAgente", "statement": '{{BEGIN_init.acao}}="MiaAgente"'})
    fluxo["config"].append({"name": "PARSE_MiaAgente", "response_model": {"ok": "", "erro": "", "agente_json": ""}, "jsonata": r8.AGENTE})
    paths = fluxo["tree"].rstrip(";").split(";")
    assert (BASE + ".CASE_MiaComando") in paths, "arvore do 8784 diferente do esperado"
    paths += [BASE + ".CASE_MiaAgente", BASE + ".CASE_MiaAgente.PARSE_MiaAgente"]
    assert len(set(paths)) == len(paths)
    sufixo = ";" if fluxo["tree"].endswith(";") else ""
    fluxo["tree"] = ";".join(paths) + sufixo
    novos = sorted(b["name"] for b in fluxo["config"] if b["name"] not in ob)
    alt = sorted(b["name"] for b in fluxo["config"] if b["name"] in ob and b != ob[b["name"]])
    assert novos == ["CASE_MiaAgente", "PARSE_MiaAgente"], novos
    assert alt == ["PARSE_MiaComando"], alt
    print("[8784] novos:", novos, "| alterados:", alt, "| MiaComando %d -> %d bytes | MiaAgente %d bytes" % (len(ob["PARSE_MiaComando"]["jsonata"]), len(r5.COMANDO2), len(r8.AGENTE)))
    if not APPLY:
        return
    bk = backup("8784", d, "R12-AGENTE-8784")
    n = put("8784", fluxo, token)
    d2, f2, _ = pull("8784", token)
    b2 = {b["name"]: b for b in f2["config"]}
    assert b2["PARSE_MiaComando"]["jsonata"] == r5.COMANDO2, "MiaComando nao gravou"
    assert b2["PARSE_MiaAgente"]["jsonata"] == r8.AGENTE and "CASE_MiaAgente.PARSE_MiaAgente" in f2["tree"], "MiaAgente nao gravou"
    for nome, b in ob.items():
        if nome not in ("PARSE_MiaComando",):
            assert b2.get(nome) == b, "bloco alterado indevidamente: " + nome
    print("[8784] DEPLOY OK b64=%d backup=%s" % (n, bk))


def deploy_8238():
    d, fluxo, token = pull("8238")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    ob = {b["name"]: b for b in orig["config"]}
    by = {b["name"]: b for b in fluxo["config"]}
    shell = bs.build()
    node_check(shell.replace("{{PARSE_MiniApp.nx_b64}}", "x").replace("{{PARSE_MiniApp.form_base64}}", "x"), "shellv4")
    form = open("r10_form_v2.html", encoding="utf-8").read()
    for ph in ("__USER_NAME_HTML__", "__USER_EMAIL_HTML__", "__USER_NAME_ATTR__", "__USER_EMAIL_ATTR__", "__CLIENT_NAME_ATTR__", "__USER_COSTCENTER_ATTR__", "__MAESTRO_URL_JSON__", "__CONTEXT_TOKEN_JSON__", "__CATEGORIES_JSON__"):
        assert ph in form, "placeholder ausente no formulario: " + ph
    b64 = _lzss.compress(form)
    assert _lzss.decode_template(b64) == form, "round-trip LZSS falhou"
    node_check(form.replace("__MAESTRO_URL_JSON__", '""').replace("__CONTEXT_TOKEN_JSON__", '""').replace("__CATEGORIES_JSON__", "[]"), "formv2")
    by["PARSE_External_MiniApp"]["jsonata"] = shell
    const = next(c for c in fluxo["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
    antigo = const["value"]
    const["value"] = b64
    alt = sorted(b["name"] for b in fluxo["config"] if b != ob[b["name"]])
    assert alt == ["PARSE_External_MiniApp"], alt
    oc = {c["key"]: c for c in orig["constants"]}
    calt = sorted(c["key"] for c in fluxo["constants"] if c != oc[c["key"]])
    assert calt == ["CST_FORM_TEMPLATE_LZSS"], calt
    print("[8238] alterados:", alt, calt, "| casca %d -> %d | formulario b64 %d -> %d (html %d)" % (len(ob["PARSE_External_MiniApp"]["jsonata"]), len(shell), len(antigo), len(b64), len(form)))
    if not APPLY:
        return
    bk = backup("8238", d, "R12-CASCA-FORM-8238")
    n = put("8238", fluxo, token)
    d2, f2, _ = pull("8238", token)
    b2 = {b["name"]: b for b in f2["config"]}
    assert b2["PARSE_External_MiniApp"]["jsonata"] == shell, "casca nao gravou"
    c2 = next(c for c in f2["constants"] if c["key"] == "CST_FORM_TEMPLATE_LZSS")
    assert _lzss.decode_template(c2["value"]) == form, "formulario nao gravou"
    for nome, b in ob.items():
        if nome != "PARSE_External_MiniApp":
            assert b2.get(nome) == b, "bloco alterado indevidamente: " + nome
    print("[8238] DEPLOY OK b64=%d backup=%s" % (n, bk))


if "8784" in ONLY:
    deploy_8784()
if "8238" in ONLY:
    deploy_8238()
if not APPLY:
    print("DRY-RUN ok (use --apply)")
