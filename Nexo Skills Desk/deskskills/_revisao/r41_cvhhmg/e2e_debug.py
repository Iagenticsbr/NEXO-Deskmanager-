# -*- coding: utf-8 -*-
"""Diagnostico do E2E no cvhhmg: respostas cruas das 1as chamadas. Escritas de teste sao desfeitas no fim."""
import sys, os, json, re, time, base64, importlib.util, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e2e_cvhhmg_ctx as K   # monta ctx sem rodar o fluxo
E, ctx, TOKEN = K.E, K.ctx, K.TOKEN
ADM = ctx["FRAMES"]["adm"]; mctx = E._sign(ctx["SECRET"], ctx["MASTER"], "Ronaldo Bueno")
def tryp(nome, url, body):
    try:
        r = E._post(url, body); print(nome, "->", json.dumps(r, ensure_ascii=False)[:400])
    except Exception as e:
        print(nome, "EXC", type(e).__name__, str(e)[:300])
tryp("LerConfigNexo", ADM, {"acao": "LerConfigNexo", "ctx": mctx})
tryp("ListarAlcadaCompra", ADM, {"acao": "ListarAlcadaCompra", "ctx": mctx})
tryp("listar_aprovadores", ctx["MAESTRO_URL"], {"case": "listar_aprovadores"})
# escrita direta na table de RC (origem 1 -> destino 10)
row = {"Chave": "", "Campo26": "RC-DBG-01", "Campo27": "[TESTE REG] dbg", "Campo48": "[TESTE REG]", "Campo52": "PAC-DBG"}
try:
    out = E._tbl(TOKEN, "TablesMaestro1", {"TTableMaestro": row}, "PUT"); print("PUT T1->10:", out[:300])
    ch = out.strip().strip('"')
    if ch and ch.isdigit():
        print("DELETE:", E._tbl(TOKEN, "TablesMaestro1", {"Chave": ch}, "DELETE")[:100])
except urllib.error.HTTPError as e:
    print("PUT HTTPError", e.code, e.read()[:300])
ev = {"Chave": "", "Campo26": "DBG", "Campo27": "Dbg", "Campo28": "x", "Campo29": "2026-01-01 00:00:00", "Campo30": "", "Campo31": "{}"}
try:
    out = E._tbl(TOKEN, "TablesMaestro21", {"TTableMaestro": ev}, "PUT"); print("PUT T21->26:", out[:300])
    ch = out.strip().strip('"')
    if ch and ch.isdigit():
        print("DELETE:", E._tbl(TOKEN, "TablesMaestro21", {"Chave": ch}, "DELETE")[:100])
except urllib.error.HTTPError as e:
    print("PUT HTTPError", e.code, e.read()[:300])
