# -*- coding: utf-8 -*-
"""Correcao de roteamento no 8704: PARSE_Resumo estava pendurado DIRETO sob TRUE_Existe_Tipo_de_Acao
(sem CASE), entao executava para qualquer acao, ignorando acao=Dashboards. Adiciona CASE_Resumo
(statement acao="Resumo") e repende PARSE_Resumo sob ele. O bloco PARSE_Resumo NAO muda (so a arvore).
Uso: python fix_rota_8704.py [--apply]"""
import sys, json
from dm_deploy import pull, backup, put, bloco

CHAVE = "8704"


def main(apply):
    d, fluxo, token = pull(CHAVE)
    orig = json.loads(d["TMaestro"]["Fluxo"])
    orig_by = {b["name"]: b for b in orig["config"]}
    by = {b["name"]: b for b in fluxo["config"]}
    assert "PARSE_Resumo" in by and "PARSE_Dashboards" in by, "estrutura inesperada"

    if "CASE_Resumo" not in by:
        fluxo["config"].append({"name": "CASE_Resumo", "statement": '{{BEGIN_init.acao}}="Resumo"'})

    TRUE = "BEGIN_init.PARSE_ConfigNX.PARSE_Authorization.IF_Existe_Tipo_de_Acao.TRUE_Existe_Tipo_de_Acao"
    old = TRUE + ".PARSE_Resumo"
    new_case = TRUE + ".CASE_Resumo"
    new_parse = TRUE + ".CASE_Resumo.PARSE_Resumo"

    paths = fluxo["tree"].rstrip(";").split(";")
    assert old in paths, "nao achei PARSE_Resumo pendurado direto sob TRUE: %s" % old
    novo = []
    for p in paths:
        if p == old:
            novo.append(new_case)
            novo.append(new_parse)
        else:
            novo.append(p)
    assert len(set(novo)) == len(novo), "duplicado"
    fluxo["tree"] = ";".join(novo) + ";"

    # PARSE_Resumo (bloco) deve permanecer identico
    assert bloco(fluxo, "PARSE_Resumo") == orig_by["PARSE_Resumo"], "PARSE_Resumo mudou!"
    novos = [b["name"] for b in fluxo["config"] if b["name"] not in orig_by]
    alterados = [b["name"] for b in fluxo["config"] if b["name"] in orig_by and b != orig_by[b["name"]]]
    print("novos:", novos, "| alterados:", alterados)
    assert alterados == [], "nenhum bloco deveria mudar, so a arvore: %s" % alterados
    print("tree:", len(paths), "->", len(novo))

    if not apply:
        print("DRY-RUN ok")
        return
    bk = backup(CHAVE, d, "REV-DASH-ROTA-8704")
    n = put(CHAVE, fluxo, token)
    d2, f2, _ = pull(CHAVE, token)
    assert new_parse in f2["tree"] and new_case in f2["tree"], "arvore nao gravou"
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))


if __name__ == "__main__":
    main("--apply" in sys.argv)
