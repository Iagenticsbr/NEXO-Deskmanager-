# -*- coding: utf-8 -*-
"""Print so do card do funil. preview: HTML novo com dados de exemplo; live: tela real do hmg (so leitura).
uso: python funil_shot.py preview|live <saida.png>"""
import sys, os, json
from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
modo, saida = sys.argv[1], os.path.abspath(sys.argv[2])
with sync_playwright() as p:
    try:
        b = p.chromium.launch(channel="chrome", headless=True)
    except Exception:
        b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_page(viewport={"width": 1366, "height": 900})
    if modo == "preview":
        html = open(os.path.join(AQUI, "novo", "PARSE_Page_Html.txt"), encoding="utf-8").read()
        dados = json.load(open(os.path.join(AQUI, "novo", "dados_exemplo.json"), encoding="utf-8"))
        dados["estrategico"]["funil"] = [{"etapa": "RC", "qtd": 140, "conv_pct": 0}, {"etapa": "Aprovadas (alcada)", "qtd": 98, "conv_pct": 70.0},
                                        {"etapa": "RFQ", "qtd": 61, "conv_pct": 62.2}, {"etapa": "OC", "qtd": 24, "conv_pct": 39.3}]
        pg.route("**/*.lambda-url.*/**", lambda r, q: r.fulfill(status=200, headers={"content-type": "application/json"},
                 body=json.dumps({"ok": "S", "dados_json": json.dumps(dados)} if "Dashboards" in (q.post_data or "") else {"ok": "N"})))
        pg.route("https://preview.local/", lambda r, q: r.fulfill(status=200, body=html, headers={"content-type": "text/html; charset=utf-8"}))
        pg.goto("https://preview.local/")
    else:
        sys.argv = ["shots.py"]
        src = open(os.path.join(AQUI, "shots.py"), encoding="utf-8").read().split("os.makedirs(SAIDA")[0]
        g = {"__file__": os.path.join(AQUI, "shots.py")}
        exec(src, g)
        pg.add_init_script(g["INIT"])
        pg.goto(g["URL"], timeout=90000)
    pg.wait_for_selector("#funilvg .fstep", timeout=90000)
    pg.wait_for_timeout(1500)
    pg.locator("#funilvg").locator("xpath=..").screenshot(path=saida)
    print("ok", saida, pg.evaluate("[...document.querySelectorAll('#funilvg .fstep')].map(e=>e.innerText.replace(/\\n/g,' '))"))
    b.close()
