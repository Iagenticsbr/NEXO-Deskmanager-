# -*- coding: utf-8 -*-
"""R15 deploy (dry-run por padrao; --apply grava):
  8784: MiaComando (periodo no /spend) + MiaAgente (ajuda de periodo)
  8704: guard 'master' passa a aceitar tambem master por PERFIL (Table 21) em Dashboards, Historicos e Resumo (antes: so CST_NX_MASTERS)
  8195: Listar/Dossie: master por perfil enxerga todas as RFQs (antes: so a constante)
  8238: casca (menu '/' com periodo no /spend)
Backup antes de cada PUT; verifica que SO os blocos esperados mudaram."""
import sys, json, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from dm_deploy import pull, backup, put, node_check
import r5_comandos_backend as r5
import r8_agent_backend as r8
import r7_hist_backend as r7
import dash_backend as db
import r9_build_shell as bs

APPLY = "--apply" in sys.argv
ONLY = [a for a in sys.argv[1:] if a in ("8784", "8704", "8195", "8238")] or ["8784", "8704", "8195", "8238"]


def finalizar(chave, tag, d, fluxo, token, esperado, checagens):
    orig = json.loads(d["TMaestro"]["Fluxo"])
    ob = {b["name"]: b for b in orig["config"]}
    alt = sorted(b["name"] for b in fluxo["config"] if b != ob.get(b["name"]))
    assert alt == sorted(esperado), "blocos alterados inesperados: %s" % alt
    print("[%s] blocos alterados: %s" % (chave, alt))
    if not APPLY:
        return
    bk = backup(chave, d, tag)
    n = put(chave, fluxo, token)
    d2, f2, _ = pull(chave, token)
    b2 = {b["name"]: b for b in f2["config"]}
    for nome, b in ob.items():
        if nome not in esperado:
            assert b2.get(nome) == b, "bloco alterado indevidamente: " + nome
    for nome, esperado_code in checagens.items():
        assert b2[nome]["jsonata"] == esperado_code, "nao gravou: " + nome
    print("[%s] DEPLOY OK b64=%d backup=%s" % (chave, n, bk))


def d8784():
    d, fl, tk = pull("8784")
    by = {b["name"]: b for b in fl["config"]}
    ch = {"PARSE_MiaComando": r5.COMANDO2, "PARSE_MiaAgente": r8.AGENTE}
    for n, c in ch.items():
        compile(c.split("\n", 1)[1], n, "exec"); c.encode("cp1252")
        by[n]["jsonata"] = c
    finalizar("8784", "R15-SPEND-8784", d, fl, tk, list(ch), ch)


def d8704():
    d, fl, tk = pull("8704")
    by = {b["name"]: b for b in fl["config"]}
    # guard novo = trecho do DASHBOARDS atual
    src = db.DASHBOARDS
    i0 = src.index(" import requests, json as _j, datetime, time as _t")
    i1 = src.index(" def _rows(tid):")
    guard = src[i0:i1]
    resumo = by["PARSE_Resumo"]["jsonata"]
    j0 = resumo.index(" import requests, json as _j, datetime, time as _t")
    j1 = resumo.index(" def _api(memoria):")
    resumo_novo = resumo[:j0] + guard + resumo[j1:]
    ch = {"PARSE_Dashboards": db.DASHBOARDS, "PARSE_Historicos": r7.HISTORICOS, "PARSE_Resumo": resumo_novo}
    for n, c in ch.items():
        compile(c.split("\n", 1)[1], n, "exec"); c.encode("cp1252")
        by[n]["jsonata"] = c
    finalizar("8704", "R15-MASTERPERFIL-8704", d, fl, tk, list(ch), ch)


def d8195():
    d, fl, tk = pull("8195")
    by = {b["name"]: b for b in fl["config"]}
    A = '   if email and email in masters:\n    info["perfis"] = ["master"]\n    return None, info\n'
    N = ('   if email and email not in masters:\n'
         '    try:\n'
         '     _pl = sorted([x for x in _rows(H, 21, "PERFIL:" + email) if x.get("Campo27") == "PerfilAcesso" and str(x.get("Campo26", "")) == "PERFIL:" + email], key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))\n'
         '     if _pl:\n'
         '      _pd = _jv.loads(_pl[-1].get("Campo31") or "{}")\n'
         '      if str(_pd.get("ativo", "S")).upper() != "N" and "master" in (_pd.get("perfis") or []):\n'
         '       masters = masters + [email]\n'
         '    except Exception:\n'
         '     pass\n') + A
    ch = {}
    for n in ("PARSE_Listar", "PARSE_Dossie"):
        c = by[n]["jsonata"]
        assert c.count(A) == 1, "ancora nao unica em " + n
        novo = c.replace(A, N, 1)
        compile(novo.split("\n", 1)[1], n, "exec"); novo.encode("cp1252")
        by[n]["jsonata"] = novo
        ch[n] = novo
    finalizar("8195", "R15-MASTERPERFIL-8195", d, fl, tk, list(ch), ch)


def d8238():
    d, fl, tk = pull("8238")
    by = {b["name"]: b for b in fl["config"]}
    shell = bs.build()
    node_check(shell.replace("{{PARSE_MiniApp.nx_b64}}", "x").replace("{{PARSE_MiniApp.form_base64}}", "x"), "shellv4b")
    by["PARSE_External_MiniApp"]["jsonata"] = shell
    finalizar("8238", "R15-CASCA-8238", d, fl, tk, ["PARSE_External_MiniApp"], {"PARSE_External_MiniApp": shell})


if "8784" in ONLY: d8784()
if "8704" in ONLY: d8704()
if "8195" in ONLY: d8195()
if "8238" in ONLY: d8238()
if not APPLY:
    print("DRY-RUN ok (use --apply)")
