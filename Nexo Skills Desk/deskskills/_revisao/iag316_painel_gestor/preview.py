# -*- coding: utf-8 -*-
"""Preview local da tela nova com dados ficticios (novo/dados_exemplo.json). Nao acessa o Desk.

As chamadas ao webhook sao interceptadas e respondidas localmente.
uso: python preview.py [pasta_saida]
"""
import os, sys, json
from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "prints", "preview"))
html = open(os.path.join(AQUI, "novo", "PARSE_Page_Html.txt"), encoding="utf-8").read()
dados = json.load(open(os.path.join(AQUI, "novo", "dados_exemplo.json"), encoding="utf-8"))
os.makedirs(SAIDA, exist_ok=True)
logs = []


def api(route, request):
    try:
        body = json.loads(request.post_data or "{}")
    except Exception:
        body = {}
    if body.get("acao") == "Dashboards":
        out = {"ok": "S", "dados_json": json.dumps(dados, ensure_ascii=False)}
    else:
        out = {"ok": "N", "erro": "preview local"}
    route.fulfill(status=200, body=json.dumps(out), headers={"content-type": "application/json", "access-control-allow-origin": "*"})


with sync_playwright() as p:
    try:
        b = p.chromium.launch(channel="chrome", headless=True)
    except Exception:
        b = p.chromium.launch(channel="msedge", headless=True)
    for W, H in [(1366, 768), (390, 800)]:
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.on("pageerror", lambda e: logs.append("[pageerror] %s" % str(e)[:300]))
        pg.on("console", lambda m: logs.append("[console] %s" % m.text[:200]) if m.type == "error" else None)
        pg.route("**/*.lambda-url.*/**", api)
        pg.route("https://preview.local/", lambda r, q: r.fulfill(status=200, body=html, headers={"content-type": "text/html; charset=utf-8"}))
        pg.goto("https://preview.local/")
        pg.wait_for_timeout(2500)
        pg.screenshot(path=os.path.join(SAIDA, "geral_%dx%d.png" % (W, H)), full_page=True)
        if W == 1366:
            with pg.expect_download(timeout=60000) as dl:
                pg.click("text=Baixar report")
            nome = dl.value.suggested_filename
            dl.value.save_as(os.path.join(SAIDA, "report-exemplo" + os.path.splitext(nome)[1]))
            logs.append("[download] " + nome)
        pg.close()
    b.close()

pdf = os.path.join(SAIDA, "report-exemplo.pdf")
if os.path.exists(pdf):
    from render_pdf import render
    render(pdf, os.path.join(SAIDA, "report_exemplo"))
print("\n".join(logs) or "sem erros JS")
print("preview em", SAIDA)
