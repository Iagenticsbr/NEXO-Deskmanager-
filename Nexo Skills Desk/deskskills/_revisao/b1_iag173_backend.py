# -*- coding: utf-8 -*-
"""IAG-173 backend: PARSE_Dossie expoe o que o fornecedor preencheu
(campos_extras Campo45, versoes Campo44, moeda Campo39, preco_net Campo40, unidade Campo41, texto_anexo Campo38).
Uso: python b1_iag173_backend.py [--apply]
"""
import sys, json
from dm_deploy import pull, backup, put, bloco

OLD = ('''   propostas.append({"chave": str(p.get("Chave")), "fornecedor": p.get("Campo28", ""), "preco": ("%.2f" % _preco(p)),
    "prazo": p.get("Campo29", ""), "condicao": p.get("Campo30", ""), "obs": p.get("Campo31", ""),
    "data": p.get("Campo32", ""), "status": p.get("Campo33", ""), "anexos": anexos, "chave_fornecedor": str(p.get("Campo27") or ""),
    "valor_negociado": valorNeg, "motivo_aprovacao": p.get("Campo36", ""), "economia": economia, "economia_pct": economiaPct})''')

NEW = ('''   try:
    campos_extras = _jx.loads(p.get("Campo45") or "{}")
    if not isinstance(campos_extras, dict):
     campos_extras = {}
   except Exception:
    campos_extras = {}
   try:
    versoes = _jx.loads(p.get("Campo44") or "[]")
    if not isinstance(versoes, list):
     versoes = []
   except Exception:
    versoes = []
   propostas.append({"chave": str(p.get("Chave")), "fornecedor": p.get("Campo28", ""), "preco": ("%.2f" % _preco(p)),
    "prazo": p.get("Campo29", ""), "condicao": p.get("Campo30", ""), "obs": p.get("Campo31", ""),
    "data": p.get("Campo32", ""), "status": p.get("Campo33", ""), "anexos": anexos, "chave_fornecedor": str(p.get("Campo27") or ""),
    "valor_negociado": valorNeg, "motivo_aprovacao": p.get("Campo36", ""), "economia": economia, "economia_pct": economiaPct,
    "moeda": p.get("Campo39", "") or "BRL", "preco_net": p.get("Campo40", ""), "unidade": p.get("Campo41", ""),
    "campos_extras": campos_extras, "versoes": versoes, "texto_anexo": (p.get("Campo38", "") or "")[:4000]})''')

# precisa de _jx (json) disponivel no escopo onde propostas sao montadas
IMPORT_MARK = "\n import json, requests\n b = memoria.get"
IMPORT_NEW = "\n import json, requests\n _jx = json\n b = memoria.get"


def main(apply):
    d, fluxo, token = pull("8195")
    orig = json.loads(d["TMaestro"]["Fluxo"])
    by = {b["name"]: b for b in fluxo["config"]}
    code = by["PARSE_Dossie"]["jsonata"]
    assert "campos_extras" not in code, "ja aplicado"
    assert code.count(OLD) == 1, "ancora OLD propostas (%d)" % code.count(OLD)
    code = code.replace(OLD, NEW, 1)
    assert code.count(IMPORT_MARK) == 1, "ancora import (%d)" % code.count(IMPORT_MARK)
    code = code.replace(IMPORT_MARK, IMPORT_NEW, 1)
    compile(code.split("\n", 1)[1], "dossie", "exec")
    by["PARSE_Dossie"]["jsonata"] = code
    difs = [x["name"] for x in fluxo["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
    assert difs == ["PARSE_Dossie"], difs
    print("PARSE_Dossie: ok, compile OK, so esse bloco mudou (%d bytes)" % len(code))
    if not apply:
        return
    bk = backup("8195", d, "IAG-173-BE-8195")
    n = put("8195", fluxo, token)
    d2, f2, _ = pull("8195", token)
    assert "campos_extras" in bloco(f2, "PARSE_Dossie")["jsonata"], "verificacao pos-PUT falhou"
    print("DEPLOY OK b64=%d backup=%s" % (n, bk))


if __name__ == "__main__":
    main("--apply" in sys.argv)
