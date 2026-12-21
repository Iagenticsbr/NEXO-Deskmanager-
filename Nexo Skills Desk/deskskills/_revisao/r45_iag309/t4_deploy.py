# -*- coding: utf-8 -*-
"""R45 / IAG-309 - deploy seguro (dry-run por padrao).
  python t4_deploy.py hmg                      # dry-run dos 3 Maestros
  python t4_deploy.py hmg --apply --so 8545
Mapa: Central de Compradores 8784->hmg 8545 (backend v3 do parecer, SalvarConfigNexo, tela v3),
Operacoes 8495->hmg 8538 (lembrete no FUPAutomatico das 08:00), RFQ Agent 8195->hmg 8531 (dossie v2 + aba Selecao).
Para cada Maestro: pull vivo, patch, travas (compile/node --check/{{/palavras proibidas/so os blocos esperados mudam/
tree e constantes iguais), backup em _revisao/backups/R45-IAG309-*, PUT com retry e verificacao de persistencia."""
import copy, json, os, sys, time
from _base import Amb, AQUI
import t3_deploy as D  # helpers da R44 (bloco, node_check, tree_ok, conferir)
import front_8545_v3, front_8531_v2, fup_8538, cfg_8545

MAPA = {"hmg": {"central": "8545", "ops": "8538", "rfq": "8531"}, "iagentics": {"central": "8784", "ops": "8495", "rfq": "8195"}}
SRC = open(os.path.join(AQUI, "src", "PARSE_ParecerTecnico.py"), encoding="utf-8").read()


def _py_ok(codigo, nome):
    for p in ("{{",) + D.PROIBIDAS:
        assert p not in codigo, "%s contem '%s'" % (nome, p)
    codigo.encode("cp1252")
    compile(codigo, nome, "exec")


HOTFIX = "--hotfix" in sys.argv  # so troca o codigo Python ja publicado (backend do parecer e FUPAuto)


def preparar_central(fluxo):
    _py_ok(SRC, "PARSE_ParecerTecnico")
    if HOTFIX:
        bk = D.bloco(fluxo, "PARSE_ParecerTecnico")
        assert "IAG-309" in bk["jsonata"] and bk["jsonata"] != SRC, "hotfix: backend IAG-309 nao publicado ou ja igual"
        bk["jsonata"] = SRC
        return ["PARSE_ParecerTecnico"], []
    bk = D.bloco(fluxo, "PARSE_ParecerTecnico")
    assert "IAG-309" not in bk["jsonata"], "backend IAG-309 ja publicado"
    bk["jsonata"] = SRC
    sc = D.bloco(fluxo, "PARSE_SalvarConfigNexo")
    sc["jsonata"] = cfg_8545.patch(sc["jsonata"])
    _py_ok(sc["jsonata"], "PARSE_SalvarConfigNexo")
    pg = D.bloco(fluxo, "PARSE_Page_Html")
    antes = pg["jsonata"]
    pg["jsonata"] = front_8545_v3.upgrade(antes)
    assert pg["jsonata"].count("{{") == antes.count("{{"), "front introduziu '{{'"
    D.node_check(pg["jsonata"], "8545")
    return ["PARSE_Page_Html", "PARSE_ParecerTecnico", "PARSE_SalvarConfigNexo"], []


def preparar_ops(fluxo):
    b = D.bloco(fluxo, "PARSE_FUPAuto")
    if HOTFIX:
        # remove o trecho IAG-309 publicado (FUNC + CALL antigos) e aplica o novo sobre o codigo original
        velho = b["jsonata"]
        i = velho.index("\n # IAG-309 lembrete do parecer tecnico (pendente e vencido)")
        j = velho.index(fup_8538.ANCORA_FUNC)
        k = velho.index("\n # IAG-309 lembrete do parecer tecnico (isolado")
        z = velho.index(fup_8538.ANCORA_CALL)
        original = velho[:i] + velho[j:k] + velho[z:]
        assert fup_8538.MARCA not in original, "hotfix: nao consegui isolar o codigo original"
        b["jsonata"] = fup_8538.patch(original)
        _py_ok(b["jsonata"], "PARSE_FUPAuto")
        return ["PARSE_FUPAuto"], []
    b["jsonata"] = fup_8538.patch(b["jsonata"])
    _py_ok(b["jsonata"], "PARSE_FUPAuto")
    return ["PARSE_FUPAuto"], []


def preparar_rfq(fluxo):
    pg = D.bloco(fluxo, "PARSE_Page_Html")
    antes = pg["jsonata"]
    pg["jsonata"] = front_8531_v2.upgrade(antes)
    assert pg["jsonata"].count("{{") == antes.count("{{"), "front introduziu '{{'"
    D.node_check(pg["jsonata"], "8531")
    return ["PARSE_Page_Html"], []


def deploy(A, chave, prep, apply):
    d, fluxo = A.pull(chave)
    orig = copy.deepcopy(fluxo)
    mudados, novos = prep(fluxo)
    D.conferir(orig, fluxo, mudados, novos)
    nc, _ = D.tree_ok(fluxo)
    assert fluxo["tree"] == orig["tree"], "tree mudou"
    print("[%s] %s: muda %s | tree %d caminhos | fluxo %d -> %d bytes" % (
        chave, d["TMaestro"].get("Nome"), mudados, nc, len(json.dumps(orig, ensure_ascii=False)), len(json.dumps(fluxo, ensure_ascii=False))))
    if not apply:
        return None
    bk = A.backup(chave, d, "R45-IAG309")
    print("  backup:", bk)
    for ciclo in range(1, 6):
        A.put_fluxo(chave, fluxo)
        time.sleep(3)
        d2, f2 = A.pull(chave)
        if all(D.bloco(f2, x) == D.bloco(fluxo, x) for x in mudados) and f2.get("tree") == fluxo["tree"]:
            D.conferir(orig, f2, mudados, novos)
            print("  [%s] DEPLOY OK (ciclo %d), conferido apos o PUT" % (chave, ciclo))
            return bk
        print("  ciclo %d: PUT respondeu mas nao persistiu, repetindo" % ciclo)
    raise RuntimeError("deploy do %s nao persistiu apos 5 ciclos (backup %s)" % (chave, bk))


if __name__ == "__main__":
    amb = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "hmg"
    apply = "--apply" in sys.argv
    so = sys.argv[sys.argv.index("--so") + 1].split(",") if "--so" in sys.argv else None
    m = MAPA[amb]
    A = Amb(amb)
    A.login()
    for chave, prep in ((m["central"], preparar_central), (m["ops"], preparar_ops), (m["rfq"], preparar_rfq)):
        if HOTFIX and chave == m["rfq"]:
            continue
        if so and chave not in so:
            continue
        deploy(A, chave, prep, apply)
    print("APLICADO" if apply else "DRY-RUN (nada gravado). Use --apply para publicar.")
