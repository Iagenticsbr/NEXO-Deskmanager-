# -*- coding: utf-8 -*-
"""Teste de interface do DeskMail SEM tocar no Desk: sobe um servidor HTTP local que serve a pagina
(com o ticket injetado) e responde as chamadas da API pelo Sandbox (Tables em memoria, SMTP falso).
Percorre Painel, Configuracoes (salva SMTP), Templates (cria), Campanhas (cria e inicia) e Monitor.
Falha se houver erro de JavaScript. Uso: python tools/teste_ui.py"""
import os, sys, json, base64, zlib, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http.server import BaseHTTPRequestHandler, HTTPServer
from sandbox import Sandbox, FakeSMTP
from dm import RAIZ
import deploy
from playwright.sync_api import sync_playwright

SH = os.path.join(RAIZ, "shots")
os.makedirs(SH, exist_ok=True)
sb = Sandbox()
TICKET = sb.ticket()
pag = open(os.path.join(RAIZ, "embeds", "pagina.html"), encoding="utf-8").read()
pag = pag.replace("__URL_API__", "/api").replace("__URL_RASTREIO__", "/r?get=true").replace("__TICKET__", TICKET)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(pag.encode("utf-8"))

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or "0")
        corpo = json.loads(self.rfile.read(n) or "{}")
        acao = corpo.get("acao")
        try:
            res = sb.chamar("api", corpo)
        except Exception as e:
            res = {"ok": "N", "erro": str(e)}
        out = json.dumps(res).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(out)


srv = HTTPServer(("127.0.0.1", 0), H)
porta = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % porta
erros, passos, falhas = [], [], []
with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (1366, 390):
        pg = b.new_page(viewport={"width": larg, "height": 900})
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
        pg.goto(base)

        def shot(nome):
            pg.screenshot(path=os.path.join(SH, "%s_%d.png" % (nome, larg)))
            passos.append("%s_%d" % (nome, larg))
        pg.wait_for_selector("#app .card, #app .empty", timeout=15000)
        time.sleep(0.5)
        shot("painel")
        if larg == 390:
            pg.click("#btMenu"); time.sleep(0.3); shot("menu_390")
            pg.click('.ni[data-v=campanhas]'); pg.wait_for_selector("#app .card", timeout=8000); time.sleep(0.3); shot("campanhas_390")
            larg_doc = pg.evaluate("document.documentElement.scrollWidth")
            if larg_doc > 400:
                falhas.append("rolagem horizontal no celular: %dpx" % larg_doc)
            pg.close()
            continue
        # Configuracoes: salvar SMTP
        pg.click('.ni[data-v=config]'); pg.wait_for_selector("#sm_host", timeout=8000); time.sleep(0.3)
        pg.fill("#sm_host", "smtp.ex.com"); pg.fill("#sm_user", "u@ex.com"); pg.fill("#sm_pass", "segredo"); pg.fill("#sm_rem", "u@ex.com")
        shot("config")
        pg.click("button:has-text('Salvar SMTP')"); time.sleep(0.6)
        # Templates: criar
        pg.click('.ni[data-v=templates]'); pg.wait_for_selector("#app .card", timeout=8000); time.sleep(0.3)
        pg.click("button:has-text('Novo template')"); pg.wait_for_selector("#t_nome", timeout=8000)
        pg.fill("#t_nome", "Boas-vindas"); pg.fill("#t_assunto", "Ola %nome%"); pg.fill("#t_html", "<p>Ola %nome%</p><p><a href='https://x.com'>link</a></p>")
        shot("template_editor")
        pg.click("#sheet button:has-text('Salvar')"); time.sleep(0.6)
        # Campanhas: criar e iniciar
        pg.click('.ni[data-v=campanhas]'); pg.wait_for_selector("#app .card", timeout=8000); time.sleep(0.3)
        pg.click("button:has-text('Nova campanha')"); pg.wait_for_selector("#c_nome", timeout=8000)
        pg.fill("#c_nome", "Promo de teste"); pg.fill("#c_assunto", "Oferta %nome%")
        pg.fill("#c_html", "<p>Ola %nome%</p><p><a href='https://loja.com'>Ver</a></p>")
        pg.fill("#c_dest", "Ana <ana@ex.com>\nBruno <bruno@ex.com>")
        shot("campanha_editor")
        FakeSMTP.enviados = []
        pg.click("#sheet button:has-text('Salvar e iniciar envio')"); time.sleep(1.0)
        if len(FakeSMTP.enviados) < 2:
            falhas.append("envio pela UI nao disparou (%d)" % len(FakeSMTP.enviados))
        pg.wait_for_selector("#app table", timeout=8000); time.sleep(0.3); shot("campanhas")
        # Monitor
        pg.click("button:has-text('Monitor')"); pg.wait_for_selector("#sheet .kpi", timeout=8000); time.sleep(0.4); shot("monitor")
        pg.close()
    b.close()
srv.shutdown()
print("telas:", len(passos), passos)
print("erros JS:", erros or "nenhum")
print("falhas:", falhas or "nenhuma")
sys.exit(1 if erros or falhas else 0)
