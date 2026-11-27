# -*- coding: utf-8 -*-
"""Deploy da Sala de Comando no Maestro 8704:
 - adiciona PARSE_ConfigNX (nx_secret + nx_masters copiados do 8238)
 - adiciona acao Dashboards (CASE_Dashboards + PARSE_Dashboards) pendurada em TRUE_Existe_Tipo_de_Acao
 - reescreve PARSE_Page_Html (Sala de Comando)
 - NAO altera PARSE_Resumo nem nenhum outro Maestro
Uso: python deploy_8704.py          (dry-run)
     python deploy_8704.py --apply  (deploy)
"""
import sys, json
from dm_deploy import pull, backup, put, node_check, bloco
import dash_backend
import dash_front

CHAVE = "8704"


def main(apply):
    d, fluxo, token = pull(CHAVE)
    orig = json.loads(d["TMaestro"]["Fluxo"])
    d8238, f8238, _ = pull("8238", token)
    cst = {c["key"]: c["value"] for c in f8238["constants"]}

    by = {b["name"]: b for b in fluxo["config"]}
    assert "PARSE_Resumo" in by and "PARSE_Page_Html" in by, "estrutura inesperada"
    assert "PARSE_Dashboards" not in by, "ja deployado"

    # ---- 1. PARSE_ConfigNX ----
    fluxo["config"].append({"name": "PARSE_ConfigNX",
                            "jsonata": '{\n  "nx_secret": {{CST_NX_SECRET}},\n  "nx_masters": {{CST_NX_MASTERS}}\n}',
                            "response_model": {"nx_secret": "", "nx_masters": ""}})

    # ---- 2. acao Dashboards ----
    code = dash_backend.DASHBOARDS
    compile(code.split("\n", 1)[1], "dash", "exec")  # trava: python valido
    fluxo["config"].append({"name": "CASE_Dashboards", "statement": '{{BEGIN_init.acao}}="Dashboards"'})
    fluxo["config"].append({"name": "PARSE_Dashboards", "jsonata": code,
                            "response_model": {"ok": "", "erro": "", "dados_json": ""}})

    # ---- 3. PARSE_Page_Html ----
    html = dash_front.build_html()
    node_check(html, "8704dash")
    by2 = {b["name"]: b for b in fluxo["config"]}
    by2["PARSE_Page_Html"]["jsonata"] = html

    # ---- 4. arvore: PARSE_ConfigNX entre BEGIN_init e PARSE_Authorization; CASE_Dashboards em TRUE ----
    paths = fluxo["tree"].rstrip(";").split(";")
    pref = "BEGIN_init.PARSE_Authorization"
    novo = []
    for p in paths:
        if p == pref or p.startswith(pref + "."):
            p = "BEGIN_init.PARSE_ConfigNX." + p[len("BEGIN_init."):]
        novo.append(p)
    i = novo.index("BEGIN_init")
    novo.insert(i + 1, "BEGIN_init.PARSE_ConfigNX")
    base = "BEGIN_init.PARSE_ConfigNX.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    novo.append(base + ".CASE_Dashboards")
    novo.append(base + ".CASE_Dashboards.PARSE_Dashboards")
    assert len(set(novo)) == len(novo), "caminho duplicado"
    fluxo["tree"] = ";".join(novo) + ";"

    # ---- 5. constantes ----
    keys = {c["key"]: c for c in fluxo["constants"]}
    for k in ("CST_NX_SECRET", "CST_NX_MASTERS"):
        if k in keys:
            keys[k]["value"] = cst[k]
        else:
            fluxo["constants"].append({"key": k, "value": cst[k]})

    # ---- validacao: so blocos novos/alterados esperados; PARSE_Resumo intacto ----
    orig_by = {b["name"]: b for b in orig["config"]}
    novos = [b["name"] for b in fluxo["config"] if b["name"] not in orig_by]
    alterados = [b["name"] for b in fluxo["config"] if b["name"] in orig_by and b != orig_by[b["name"]]]
    assert sorted(novos) == ["CASE_Dashboards", "PARSE_ConfigNX", "PARSE_Dashboards"], novos
    assert alterados == ["PARSE_Page_Html"], alterados
    assert bloco(fluxo, "PARSE_Resumo") == orig_by["PARSE_Resumo"], "PARSE_Resumo mudou!"
    print("novos:", novos)
    print("alterados:", alterados)
    print("tree paths:", len(paths), "->", len(novo))
    print("PARSE_Resumo intacto:", bloco(fluxo, "PARSE_Resumo") == orig_by["PARSE_Resumo"])

    if not apply:
        print("DRY-RUN ok (use --apply para deployar)")
        return

    bk = backup(CHAVE, d, "REV-DASH-8704")
    n = put(CHAVE, fluxo, token)
    d2, f2, _ = pull(CHAVE, token)
    b2 = {b["name"]: b for b in f2["config"]}
    assert "PARSE_Dashboards" in b2 and "PARSE_ConfigNX" in b2, "faltou bloco pos-PUT"
    assert "CASE_Dashboards.PARSE_Dashboards" in f2["tree"], "arvore nao gravou"
    assert "BEGIN_init.PARSE_ConfigNX.PARSE_Authorization" in f2["tree"], "ConfigNX nao gravou na arvore"
    assert b2["PARSE_Resumo"] == orig_by["PARSE_Resumo"], "PARSE_Resumo mudou pos-PUT"
    assert "Sala de Comando" in b2["PARSE_Page_Html"]["jsonata"], "HTML nao gravou"
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))


if __name__ == "__main__":
    main("--apply" in sys.argv)
