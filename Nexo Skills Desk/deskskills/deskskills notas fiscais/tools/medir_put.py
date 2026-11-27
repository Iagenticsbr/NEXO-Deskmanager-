# -*- coding: utf-8 -*-
"""Calcula o tamanho do corpo do PUT de cada fluxo (sem enviar)."""
import os, sys, json, base64, zlib, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deploy
from dm import RAIZ, ESTADO, carregar
st = carregar(ESTADO)
nx = {"tables": st["tables"], "segredo": "x" * 64, "urls": dict((k, "https://exemplo/" + "x" * 120) for k in list(st["maestros"]) + ["leitura"]), "email_recebimento": "x" * 50}
b64 = base64.b64encode(zlib.compress(json.dumps(nx).encode(), 9)).decode()
for m in sys.argv[1:] or ["recebimento", "leitura", "motor", "api", "decisoes", "certificado"]:
    code = deploy.montar_python(m, b64, None, deploy.ACOES_LEITURA if m == "api" else (deploy.ACOES_DECISAO if m == "decisoes" else None))
    fl = deploy.fluxo_padrao(code, "PARSE_X")
    enc = base64.b64encode(urllib.parse.quote(json.dumps(fl, ensure_ascii=False), safe="").encode()).decode()
    corpo = "Dados=" + urllib.parse.quote(json.dumps({"TMaestro": {"Chave": "1", "Fluxo": enc, "Panel": "FluxoMConstrutor"}}), safe="")
    print("%-12s python %6d -> PUT %6d bytes" % (m, len(code), len(corpo)))
