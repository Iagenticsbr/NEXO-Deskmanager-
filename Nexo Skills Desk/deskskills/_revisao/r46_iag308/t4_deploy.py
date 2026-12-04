# -*- coding: utf-8 -*-
"""R46 / IAG-308 - deploy seguro (dry-run por padrao).  python t4_deploy.py hmg [--apply] [--so 8545,8534,8531]
Mapa: Central 8784->hmg 8545 (backend v4, SalvarConfigNexo, tela v4), Configuracoes 8276->hmg 8534 (Regras de cotacao),
RFQ Agent 8195->hmg 8531 (Listar com 'em revisao tecnica', lista/Kanban/funil e bloco do parecer v3).
Travas: compile, palavras proibidas (inclui getattr), cp1252, node --check, so os blocos esperados mudam, tree/constantes/cron
iguais, backup R46-IAG308-*, PUT com verificacao de persistencia."""
import copy, json, os, sys, time
from _base import Amb, AQUI
import t3_deploy as D
import front_8545_v4, front_8531_v3, listar_8531, cfg_8534, cfg_8545_v2

MAPA = {"hmg": {"central": "8545", "cfg": "8534", "rfq": "8531"}, "iagentics": {"central": "8784", "cfg": "8276", "rfq": "8195"}}
SRC = open(os.path.join(AQUI, "src", "PARSE_ParecerTecnico.py"), encoding="utf-8").read()


def _py(codigo, nome):
    for p in ("{{",) + D.PROIBIDAS:
        assert p not in codigo, "%s contem '%s'" % (nome, p)
    codigo.encode("cp1252")
    compile(codigo, nome, "exec")


def _html(b, novo, tag):
    assert novo.count("{{") == b["jsonata"].count("{{"), "%s introduziu '{{'" % tag
    b["jsonata"] = novo
    D.node_check(novo, tag)


def central(f):
    _py(SRC, "PARSE_ParecerTecnico")
    b = D.bloco(f, "PARSE_ParecerTecnico")
    assert "IAG-309" in b["jsonata"] and "IAG-308" not in b["jsonata"], "backend vivo nao e a v3 da IAG-309"
    b["jsonata"] = SRC
    c = D.bloco(f, "PARSE_SalvarConfigNexo")
    c["jsonata"] = cfg_8545_v2.patch(c["jsonata"])
    _py(c["jsonata"], "PARSE_SalvarConfigNexo")
    p = D.bloco(f, "PARSE_Page_Html")
    _html(p, front_8545_v4.upgrade(p["jsonata"]), "8545")
    return ["PARSE_Page_Html", "PARSE_ParecerTecnico", "PARSE_SalvarConfigNexo"]


def configuracoes(f):
    c = D.bloco(f, "PARSE_Carregar_Config_RFQ")
    c["jsonata"] = cfg_8534.patch_carregar(c["jsonata"])
    _py(c["jsonata"], "PARSE_Carregar_Config_RFQ")
    rm = c.get("response_model")
    if isinstance(rm, dict):
        rm["parecer_mostrar_precos"] = ""
    s = D.bloco(f, "PARSE_Salvar_Config_RFQ")
    s["jsonata"] = cfg_8534.patch_salvar(s["jsonata"])
    _py(s["jsonata"], "PARSE_Salvar_Config_RFQ")
    p = D.bloco(f, "PARSE_Page_Html")
    _html(p, cfg_8534.patch_html(p["jsonata"]), "8534")
    return ["PARSE_Carregar_Config_RFQ", "PARSE_Page_Html", "PARSE_Salvar_Config_RFQ"]


def rfq(f):
    l = D.bloco(f, "PARSE_Listar")
    l["jsonata"] = listar_8531.patch(l["jsonata"])
    _py(l["jsonata"], "PARSE_Listar")
    p = D.bloco(f, "PARSE_Page_Html")
    _html(p, front_8531_v3.upgrade_dossie(front_8531_v3.patch_status(p["jsonata"])), "8531")
    return ["PARSE_Listar", "PARSE_Page_Html"]


def deploy(A, chave, prep, apply):
    d, fluxo = A.pull(chave)
    orig = copy.deepcopy(fluxo)
    mud = prep(fluxo)
    D.conferir(orig, fluxo, mud, [])
    # o tree nao muda nesta rodada (o 8534 vivo ja tem TRUE_Existe_Tipo_de_Acao duplicado no tree; nao mexo)
    assert fluxo["tree"] == orig["tree"], "tree mudou"
    print("[%s] %s: muda %s | fluxo %d -> %d bytes" % (chave, d["TMaestro"].get("Nome"), mud, len(json.dumps(orig, ensure_ascii=False)), len(json.dumps(fluxo, ensure_ascii=False))))
    if not apply:
        return
    bk = A.backup(chave, d, "R46-IAG308")
    print("  backup:", bk)
    for ciclo in range(1, 6):
        A.put_fluxo(chave, fluxo)
        time.sleep(3)
        _, f2 = A.pull(chave)
        if all(D.bloco(f2, x) == D.bloco(fluxo, x) for x in mud) and f2.get("tree") == fluxo["tree"]:
            D.conferir(orig, f2, mud, [])
            print("  [%s] DEPLOY OK (ciclo %d), conferido apos o PUT" % (chave, ciclo))
            return
        print("  ciclo %d: nao persistiu, repetindo" % ciclo)
    raise RuntimeError("deploy do %s nao persistiu (backup %s)" % (chave, bk))


if __name__ == "__main__":
    amb = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "hmg"
    apply = "--apply" in sys.argv
    so = sys.argv[sys.argv.index("--so") + 1].split(",") if "--so" in sys.argv else None
    m = MAPA[amb]
    A = Amb(amb)
    A.login()
    for chave, prep in ((m["central"], central), (m["cfg"], configuracoes), (m["rfq"], rfq)):
        if not so or chave in so:
            deploy(A, chave, prep, apply)
    print("APLICADO" if apply else "DRY-RUN (nada gravado). Use --apply para publicar.")
