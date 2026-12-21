# -*- coding: utf-8 -*-
"""R44 / IAG-307 - deploy seguro (dry-run por padrao).
  python t3_deploy.py hmg                 # dry-run dos 3 Maestros (so valida e mostra o que muda)
  python t3_deploy.py hmg --apply --so 8545
Mapa: Central de Compradores 8784->hmg 8545 (acao ParecerTecnico + tela), RFQ Agent 8195->hmg 8531 (bloco no dossie),
NEXO 8238->hmg 8533 (item de menu). Para cada Maestro: pull vivo, patch, travas (compile/node --check/{{/so os blocos
esperados mudam/tree coerente), backup em _revisao/backups/R44-IAG307-*, PUT com retry e verificacao de persistencia."""
import copy, json, os, re, subprocess, sys, time
from _env import Amb, AQUI
sys.path.insert(0, os.path.join(AQUI, "src"))
import front_8545, front_8531, front_8533  # noqa: E402

MAPA = {"hmg": {"central": "8545", "rfq": "8531", "nexo": "8533"}, "iagentics": {"central": "8784", "rfq": "8195", "nexo": "8238"}}
SRC = open(os.path.join(AQUI, "src", "PARSE_ParecerTecnico.py"), encoding="utf-8").read()
PROIBIDAS = ("exec(", "eval(", "importlib", "__import__", "subprocess", "statistics", "pickle", "marshal", "getattr(", "setattr(", "hasattr(")


def bloco(fluxo, nome):
    return next(b for b in fluxo["config"] if b["name"] == nome)


def node_check(html, tag):
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)
    for i, js in enumerate(scripts):
        fn = os.path.join(AQUI, "out", "_chk_%s_%d.js" % (tag, i))
        open(fn, "w", encoding="utf-8").write(re.sub(r"\{\{[^}]*\}\}", "null", js))
        r = subprocess.run(["node", "--check", fn], capture_output=True, text=True)
        if r.returncode != 0:
            raise AssertionError("node --check falhou no script %d de %s: %s" % (i, tag, r.stderr[:600]))
        os.remove(fn)
    return len(scripts)


def tree_ok(fluxo):
    nomes = set(b["name"] for b in fluxo["config"])
    caminhos = [p for p in fluxo["tree"].split(";") if p.strip()]
    folhas = set(p.split(".")[-1] for p in caminhos)
    falta = [p for p in caminhos if any(x not in nomes for x in p.split("."))]
    assert not falta, "tree cita blocos que nao existem: %s" % falta[:3]
    assert len(caminhos) == len(set(caminhos)), "tree com caminho duplicado"
    return len(caminhos), len(folhas)


def preparar_central(fluxo):
    nomes = [b["name"] for b in fluxo["config"]]
    for p in ("{{",) + PROIBIDAS:
        assert p not in SRC, "codigo do backend contem '%s'" % p
    SRC.encode("cp1252")
    compile(SRC, "PARSE_ParecerTecnico", "exec")
    if "PARSE_ParecerTecnico" in nomes:
        # upgrade (v1 ja publicada): troca o codigo do backend e a tela v1 pela v2
        assert "CASE_ParecerTecnico" in nomes, "PARSE sem CASE"
        bk = bloco(fluxo, "PARSE_ParecerTecnico")
        assert bk["jsonata"] != SRC, "backend ja esta nesta versao"
        bk["jsonata"] = SRC
        pg = bloco(fluxo, "PARSE_Page_Html")
        antes = pg["jsonata"]
        pg["jsonata"] = front_8545.upgrade(antes)
        assert pg["jsonata"].count("{{") == antes.count("{{"), "front introduziu '{{'"
        node_check(pg["jsonata"], "8545")
        return ["PARSE_Page_Html", "PARSE_ParecerTecnico"], []
    raiz = "BEGIN_init.PARSE_Config28.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    assert (raiz + ".CASE_PesquisaSatisfacao") in fluxo["tree"], "raiz do tree mudou"
    fluxo["config"].append({"name": "CASE_ParecerTecnico", "statement": "{{BEGIN_init.acao}}=\"ParecerTecnico\""})
    fluxo["config"].append({"name": "PARSE_ParecerTecnico", "jsonata": SRC, "response_model": {"ok": "", "erro": "", "dados_json": ""}})
    fluxo["tree"] = fluxo["tree"].rstrip(";") + ";" + raiz + ".CASE_ParecerTecnico;" + raiz + ".CASE_ParecerTecnico.PARSE_ParecerTecnico"
    pg = bloco(fluxo, "PARSE_Page_Html")
    antes = pg["jsonata"]
    pg["jsonata"] = front_8545.patch(antes)
    assert pg["jsonata"].count("{{") == antes.count("{{"), "front introduziu '{{'"
    node_check(pg["jsonata"], "8545")
    return ["PARSE_Page_Html"], ["CASE_ParecerTecnico", "PARSE_ParecerTecnico"]


def preparar_rfq(fluxo):
    pg = bloco(fluxo, "PARSE_Page_Html")
    antes = pg["jsonata"]
    pg["jsonata"] = front_8531.patch(antes)
    assert pg["jsonata"].count("{{") == antes.count("{{"), "front introduziu '{{'"
    node_check(pg["jsonata"], "8531")
    return ["PARSE_Page_Html"], []


def preparar_nexo(fluxo):
    pg = bloco(fluxo, "PARSE_External_MiniApp")
    antes = pg["jsonata"]
    pg["jsonata"] = front_8533.patch(antes)
    assert pg["jsonata"].count("{{") == antes.count("{{"), "patch introduziu '{{'"
    node_check(pg["jsonata"], "8533")
    return ["PARSE_External_MiniApp"], []


def conferir(orig, novo, mudados, novos):
    o = dict((b["name"], b) for b in orig["config"])
    n = dict((b["name"], b) for b in novo["config"])
    assert set(n) - set(o) == set(novos), "blocos novos inesperados: %s" % (set(n) - set(o))
    assert not (set(o) - set(n)), "blocos removidos: %s" % (set(o) - set(n))
    difs = sorted(k for k in o if o[k] != n[k])
    assert difs == sorted(mudados), "blocos alterados inesperados: %s" % difs
    assert orig.get("constants") == novo.get("constants"), "constantes mudaram"
    assert orig.get("cron") == novo.get("cron"), "cron mudou"


def deploy(A, chave, prep, apply):
    d, fluxo = A.pull(chave)
    orig = copy.deepcopy(fluxo)
    mudados, novos = prep(fluxo)
    conferir(orig, fluxo, mudados, novos)
    nc, nf = tree_ok(fluxo)
    tam = len(json.dumps(fluxo, ensure_ascii=False))
    print("[%s] %s: muda %s, novos %s | tree %d caminhos | fluxo %d -> %d bytes" % (
        chave, d["TMaestro"].get("Nome"), mudados, novos, nc, len(json.dumps(orig, ensure_ascii=False)), tam))
    if not apply:
        return None
    bk = A.backup(chave, d, "R44-IAG307")
    print("  backup:", bk)
    for ciclo in range(1, 6):
        A.put_fluxo(chave, fluxo)
        time.sleep(3)
        d2, f2 = A.pull(chave)
        if all(bloco(f2, x) == bloco(fluxo, x) for x in mudados + novos) and f2.get("tree") == fluxo["tree"]:
            conferir(orig, f2, mudados, novos)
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
    alvos = [(m["central"], preparar_central), (m["rfq"], preparar_rfq), (m["nexo"], preparar_nexo)]
    for chave, prep in alvos:
        if so and chave not in so:
            continue
        deploy(A, chave, prep, apply)
    print("APLICADO" if apply else "DRY-RUN (nada gravado). Use --apply para publicar.")
