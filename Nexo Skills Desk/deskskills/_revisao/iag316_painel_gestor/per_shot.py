# -*- coding: utf-8 -*-
"""Preview local do periodo personalizado (HTML novo, dados de exemplo). Confere que o pedido leva de/ate."""
import os, json
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, "prints", "preview")
html = open(os.path.join(AQUI, "novo", "PARSE_Page_Html.txt"), encoding="utf-8").read()
dados = json.load(open(os.path.join(AQUI, "novo", "dados_exemplo.json"), encoding="utf-8"))
pedidos, logs = [], []


def api(route, req):
    b = json.loads(req.post_data or "{}")
    pedidos.append({k: b.get(k) for k in ("acao", "dias", "de", "ate")})
    d = json.loads(json.dumps(dados))
    if b.get("de"):
        d["gestor"]["periodo"].update({"ini": b["de"], "fim": b["ate"], "personalizado": "S"})
    out = {"ok": "S", "dados_json": json.dumps(d)} if b.get("acao") == "Dashboards" else {"ok": "N", "erro": "preview"}
    route.fulfill(status=200, body=json.dumps(out), headers={"content-type": "application/json"})


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 1366, "height": 700})
    pg.on("pageerror", lambda e: logs.append(str(e)[:200]))
    pg.route("**/*.lambda-url.*/**", api)
    pg.route("https://preview.local/", lambda r, q: r.fulfill(status=200, body=html, headers={"content-type": "text/html; charset=utf-8"}))
    pg.goto("https://preview.local/")
    pg.wait_for_timeout(2500)
    pg.click("#per_btn")
    pg.wait_for_timeout(500)
    pg.fill("#p_de", "2026-11-01")
    pg.fill("#p_ate", "2026-11-07")
    pg.screenshot(path=os.path.join(OUT, "periodo_aberto.png"), clip={"x": 760, "y": 0, "width": 606, "height": 260})
    pg.click(".perbt .pri")
    pg.wait_for_timeout(2000)
    pg.screenshot(path=os.path.join(OUT, "periodo_aplicado.png"), clip={"x": 0, "y": 0, "width": 1366, "height": 200})
    lbl = pg.inner_text("#per_lbl")
    pg.click("text=30d")
    pg.wait_for_timeout(1500)
    lbl2 = pg.inner_text("#per_lbl")
    b.close()
print("pedidos:", pedidos)
print("rotulo depois de aplicar:", lbl, "| depois de 30d:", lbl2)
print("erros JS:", logs or "nenhum")
