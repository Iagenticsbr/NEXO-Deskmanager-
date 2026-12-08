# -*- coding: utf-8 -*-
"""Diagnostico curto (so leitura, mesmo proxy do teste_pdf): abre a pagina, chama abrirDossie e mostra
acoes bloqueadas, erros de JS e se o DOS carregou. uso: diag.py <html> <rfq>"""
import os, sys, json
AQUI = os.path.dirname(os.path.abspath(__file__))
HTMLF, RFQ = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], HTMLF, os.path.join(AQUI, "teste_fix")]
src = open(os.path.join(AQUI, "teste_pdf.py"), encoding="utf-8").read().split("with sync_playwright() as p:")[0]
g = {"__file__": os.path.join(AQUI, "teste_pdf.py"), "__name__": "x"}
exec(src, g)
from playwright.sync_api import sync_playwright
acoes = []
_px = g["proxy"]
def proxy(route, req):
    try:
        acoes.append(json.loads(req.post_data or "{}").get("acao"))
    except Exception:
        pass
    return _px(route, req)
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", headless=True)
    try:
        pg = br.new_page(viewport={"width": 1366, "height": 900})
        pg.on("pageerror", lambda e: g["log"].append("[pageerror] %s" % str(e)[:250]))
        pg.on("console", lambda m: g["log"].append("[console] " + m.text[:250]) if m.type == "error" else None)
        pg.add_init_script(g["INIT"])
        pg.route("**/*.lambda-url.*/**", proxy)
        pg.route("https://rfq.local/", lambda r, q: r.fulfill(status=200, body=g["html"], headers={"content-type": "text/html; charset=utf-8"}))
        pg.goto("https://rfq.local/")
        pg.wait_for_timeout(6000)
        try:
            pg.evaluate("r=>abrirDossie(r)", RFQ)
        except Exception as e:
            g["log"].append("[abrirDossie] " + str(e)[:250])
        pg.wait_for_timeout(15000)
        print("DOS:", pg.evaluate("()=>typeof DOS==='undefined'?'indefinido':(DOS&&DOS.rfq?DOS.rfq.rfq:'vazio')"))
    finally:
        br.close()
print("acoes:", acoes)
print("\n".join(g["log"][:25]) or "sem erro")
