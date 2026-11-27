# -*- coding: utf-8 -*-
"""Deploy (dry-run por padrao; --apply grava):
  1) 8704 Sala de Comando: +acao Historicos (CASE/PARSE novos) + PARSE_Page_Html com 3 abas novas. Nenhum outro bloco muda.
  2) 8195 RFQ Agent: remove o 'Historico de RFQs fechadas' da tela de RFQ (HTML + chamada + funcao). So PARSE_Page_Html muda.
Backup antes de cada PUT; verificacao pos-PUT."""
import sys, re, json
from dm_deploy import pull, backup, put, node_check, bloco
import r7_hist_backend as hb
import r7_hist_front as hf

APPLY = "--apply" in sys.argv
ONLY = [a for a in sys.argv[1:] if a in ("8704", "8195")] or ["8704", "8195"]


def deploy_8704():
    d, fluxo, token = pull("8704")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    by = {b["name"]: b for b in fluxo["config"]}
    assert "PARSE_Dashboards" in by and "PARSE_Historicos" not in by, "estado inesperado do 8704"
    code = hb.HISTORICOS
    compile(code.split("\n", 1)[1], "hist", "exec")
    html = hf.patch(by["PARSE_Page_Html"]["jsonata"])
    node_check(html, "8704hist")
    by["PARSE_Page_Html"]["jsonata"] = html
    fluxo["config"].append({"name": "CASE_Historicos", "statement": '{{BEGIN_init.acao}}="Historicos"'})
    fluxo["config"].append({"name": "PARSE_Historicos", "jsonata": code, "response_model": {"ok": "", "erro": "", "dados_json": ""}})
    base = "BEGIN_init.PARSE_ConfigNX.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    paths = fluxo["tree"].rstrip(";").split(";")
    assert (base + ".CASE_Dashboards") in paths, "arvore do 8704 diferente do esperado"
    paths += [base + ".CASE_Historicos", base + ".CASE_Historicos.PARSE_Historicos"]
    assert len(set(paths)) == len(paths)
    fluxo["tree"] = ";".join(paths) + ";"
    ob = {b["name"]: b for b in orig["config"]}
    novos = sorted(b["name"] for b in fluxo["config"] if b["name"] not in ob)
    alt = sorted(b["name"] for b in fluxo["config"] if b["name"] in ob and b != ob[b["name"]])
    assert novos == ["CASE_Historicos", "PARSE_Historicos"], novos
    assert alt == ["PARSE_Page_Html"], alt
    print("[8704] novos:", novos, "| alterados:", alt, "| html %d -> %d" % (len(ob["PARSE_Page_Html"]["jsonata"]), len(html)))
    if not APPLY:
        return
    bk = backup("8704", d, "R7-HIST-8704")
    n = put("8704", fluxo, token)
    d2, f2, _ = pull("8704", token)
    b2 = {b["name"]: b for b in f2["config"]}
    assert b2["PARSE_Historicos"]["jsonata"] == code and "CASE_Historicos.PARSE_Historicos" in f2["tree"], "Historicos nao gravou"
    assert b2["PARSE_Page_Html"]["jsonata"] == html, "HTML nao gravou"
    assert b2["PARSE_Dashboards"] == ob["PARSE_Dashboards"] and b2["PARSE_Resumo"] == ob["PARSE_Resumo"], "outro bloco mudou"
    print("[8704] DEPLOY OK b64=%d backup=%s" % (n, bk))


RX_BLOCO = re.compile(r'<div class="hist-wrap" id="sec_hist".*?<div class="empty" id="vazio_hist" style="display:none">Nenhuma RFQ fechada encontrada\.</div></div>', re.S)
RX_FUNC = re.compile(r"function renderHistFechadas\(\)\{.*?(?=function renderRcs\(\)\{)", re.S)


def tira_hist(h):
    assert len(RX_BLOCO.findall(h)) == 1, "bloco HTML do historico nao encontrado (1x)"
    h = RX_BLOCO.sub("", h, count=1)
    a = "renderLista();renderHistFechadas();}"
    assert h.count(a) == 1, "chamada nao encontrada"
    h = h.replace(a, "renderLista();}", 1)
    assert len(RX_FUNC.findall(h)) == 1, "funcao nao encontrada (1x)"
    h = RX_FUNC.sub("", h, count=1)
    for resto in ("renderHistFechadas", "sec_hist", "lista_hist", "h_busca", "h_periodo", "vazio_hist"):
        assert resto not in h, "sobrou referencia: " + resto
    return h


def deploy_8195():
    d, fluxo, token = pull("8195")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    b = bloco(fluxo, "PARSE_Page_Html")
    antes = b["jsonata"]
    depois = tira_hist(antes)
    node_check(depois, "8195semhist")
    b["jsonata"] = depois
    alt = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
    assert alt == ["PARSE_Page_Html"], alt
    print("[8195] html %d -> %d (removidos %d bytes) | alterados: %s" % (len(antes), len(depois), len(antes) - len(depois), alt))
    if not APPLY:
        return
    bk = backup("8195", d, "R7-RFQ-SEM-HIST-8195")
    n = put("8195", fluxo, token)
    d2, f2, _ = pull("8195", token)
    assert bloco(f2, "PARSE_Page_Html")["jsonata"] == depois, "verificacao pos-PUT falhou"
    print("[8195] DEPLOY OK b64=%d backup=%s" % (n, bk))


if "8704" in ONLY:
    deploy_8704()
if "8195" in ONLY:
    deploy_8195()
if not APPLY:
    print("DRY-RUN ok (use --apply)")
