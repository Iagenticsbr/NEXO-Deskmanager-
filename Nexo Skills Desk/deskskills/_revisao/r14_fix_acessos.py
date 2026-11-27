# -*- coding: utf-8 -*-
"""R14 - correcoes SEGURAS da auditoria de acessos (dry-run por padrao; --apply grava, com backup e verificacao):
  A) 8238 PARSE_MiniApp.build_nx: tela 'minhas' faltava no filtro 'exige' -> ninguem recebia 'Minhas requisicoes' em producao.
  B) 8784 SolicitarAprovacaoSelecao / SugerirAprovadorSelecao: exigir perfil comprador/gestor/master (antes: qualquer usuario autenticado).
  C) 8704 Resumo: exigir master (ctx HMAC), igual ao Dashboards/Historicos (antes: sem identidade; so a Torre o chama, com ctx).
Nada mais muda (verificado bloco a bloco)."""
import sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from dm_deploy import pull, backup, put
import dash_backend

APPLY = "--apply" in sys.argv
ONLY = [a for a in sys.argv[1:] if a in ("8238", "8784", "8704")] or ["8784", "8704", "8238"]


def diff_blocos(orig, novo):
    ob = {b["name"]: b for b in orig["config"]}
    return sorted(b["name"] for b in novo["config"] if b["name"] not in ob or b != ob[b["name"]])


def aplicar(chave, tag, fluxo, d, token, esperado, verifica):
    orig = json.loads(d["TMaestro"]["Fluxo"])
    alt = diff_blocos(orig, fluxo)
    assert alt == sorted(esperado), "blocos alterados inesperados: %s" % alt
    ocs = {c["key"]: c for c in orig["constants"]}
    assert all(c == ocs.get(c["key"]) for c in fluxo["constants"]), "constante alterada"
    print("[%s] blocos alterados: %s" % (chave, alt))
    if not APPLY:
        return
    bk = backup(chave, d, tag)
    n = put(chave, fluxo, token)
    d2, f2, _ = pull(chave, token)
    b2 = {b["name"]: b for b in f2["config"]}
    ob = {b["name"]: b for b in orig["config"]}
    for nome, b in ob.items():
        if nome not in esperado:
            assert b2.get(nome) == b, "bloco alterado indevidamente: " + nome
    verifica(b2)
    print("[%s] DEPLOY OK b64=%d backup=%s" % (chave, n, bk))


def fix_8784():
    d, fluxo, token = pull("8784")
    by = {b["name"]: b for b in fluxo["config"]}
    ANC = " r = _nx_guard(memoria, 'qualquer')\n if r is not True:\n  return r\n"
    ADD = (" if not (set(memoria.get(\"BEGIN_init\", {}).get(\"_perfis\") or []) & set([\"comprador\", \"gestor\", \"master\"])):\n"
           "  return {\"ok\": \"N\", \"erro\": \"Voce nao tem permissao para esta acao.\"}\n")
    alvos = ("PARSE_SolicitarAprovacaoSelecao", "PARSE_SugerirAprovadorSelecao")
    for nome in alvos:
        code = by[nome]["jsonata"]
        assert code.count(ANC) == 1 and "set([\"comprador\"" not in code, "ancora do guard nao unica em " + nome
        novo = code.replace(ANC, ANC + ADD, 1)
        compile(novo.split("\n", 1)[1], nome, "exec")
        by[nome]["jsonata"] = novo
    aplicar("8784", "R14-ACESSOS-8784", fluxo, d, token, alvos,
            lambda b2: [None for n in alvos if ADD not in b2[n]["jsonata"] and (_ for _ in ()).throw(AssertionError("patch nao gravou " + n))])


def fix_8704():
    d, fluxo, token = pull("8704")
    by = {b["name"]: b for b in fluxo["config"]}
    code = by["PARSE_Resumo"]["jsonata"]
    assert "_guard()" not in code
    src = dash_backend.DASHBOARDS
    i0 = src.index(" import requests, json as _j, datetime, time as _t")
    i1 = src.index(" def _rows(tid):")
    guard = src[i0:i1]
    marca = "def logica(memoria):\n"
    assert code.count(marca) == 1
    novo = code.replace(marca, marca + guard, 1)
    compile(novo.split("\n", 1)[1], "Resumo", "exec")
    novo.encode("cp1252")
    by["PARSE_Resumo"]["jsonata"] = novo
    aplicar("8704", "R14-ACESSOS-8704", fluxo, d, token, ["PARSE_Resumo"],
            lambda b2: (_ for _ in ()).throw(AssertionError("Resumo nao gravou")) if "_guard()" not in b2["PARSE_Resumo"]["jsonata"] else None)


def fix_8238():
    d, fluxo, token = pull("8238")
    by = {b["name"]: b for b in fluxo["config"]}
    code = by["PARSE_MiniApp"]["jsonata"]
    a = '"mia": "solicitante", "ausencia": "gestor"'
    assert code.count(a) == 1 and '"minhas"' not in code.split("exige")[1].split("}")[0], "ancora/estado inesperado"
    novo = code.replace(a, '"mia": "solicitante", "minhas": "solicitante", "ausencia": "gestor"', 1)
    compile(novo.split("\n", 1)[1], "miniapp", "exec")
    by["PARSE_MiniApp"]["jsonata"] = novo
    aplicar("8238", "R14-ACESSOS-8238", fluxo, d, token, ["PARSE_MiniApp"],
            lambda b2: (_ for _ in ()).throw(AssertionError("exige nao gravou")) if '"minhas": "solicitante"' not in b2["PARSE_MiniApp"]["jsonata"] else None)


if "8784" in ONLY:
    fix_8784()
if "8704" in ONLY:
    fix_8704()
if "8238" in ONLY:
    fix_8238()
if not APPLY:
    print("DRY-RUN ok (use --apply)")
