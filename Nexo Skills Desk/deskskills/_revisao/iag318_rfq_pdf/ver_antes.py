# -*- coding: utf-8 -*-
"""Abre uma janela do Chrome com a tela de cotacoes (8531) JA com o botao novo, sem publicar nada.
Dados reais do hmg, so leitura: qualquer acao que grava (salvar, aprovar, enviar e-mail...) e bloqueada.
Feche a janela para encerrar."""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0]]
src = open(os.path.join(AQUI, "teste_pdf.py"), encoding="utf-8").read().split("with sync_playwright() as p:")[0]
g = {"__file__": os.path.join(AQUI, "teste_pdf.py"), "__name__": "x"}
exec(src, g)
from playwright.sync_api import sync_playwright

AVISO = """(()=>{const d=document.createElement('div');d.textContent='PR\u00c9VIA LOCAL - nada aqui grava no Desk. Abra uma cota\u00e7\u00e3o e clique em "Baixar report (PDF)".';
d.style.cssText='position:fixed;left:0;right:0;bottom:0;z-index:2147483647;background:#B9770E;color:#fff;font:600 13px system-ui;padding:7px 14px;text-align:center';
document.body.appendChild(d);})()"""
with sync_playwright() as p:
    try:
        br = p.chromium.launch(channel="chrome", headless=False)
    except Exception:
        br = p.chromium.launch(channel="msedge", headless=False)
    ctx = br.new_context(viewport=None, accept_downloads=True)
    pg = ctx.new_page()
    pg.add_init_script(g["INIT"])
    pg.route("**/*.lambda-url.*/**", g["proxy"])
    pg.route("https://previa.nexo.local/", lambda r, q: r.fulfill(status=200, body=g["html"], headers={"content-type": "text/html; charset=utf-8"}))
    pg.goto("https://previa.nexo.local/")
    pg.wait_for_load_state("domcontentloaded")
    pg.evaluate(AVISO)
    pg.on("download", lambda d: d.save_as(os.path.join(os.path.expanduser("~"), "Downloads", d.suggested_filename)))
    pg.wait_for_event("close", timeout=0)
    br.close()
