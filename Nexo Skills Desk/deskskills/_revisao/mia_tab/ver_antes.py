# -*- coding: utf-8 -*-
"""IAG-322: abre o NEXO hmg real numa janela do Chrome com o Tab aplicado SO nessa janela (nada e publicado).
Fecha sozinho quando a janela e fechada."""
import os, ssl, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
import patch
AQUI = os.path.dirname(os.path.abspath(__file__))
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
HTML = patch.aplicar(open(os.path.join(AQUI, "casca.html"), encoding="utf-8").read())
CTX = ssl.create_default_context()


def handler(route, req):
    if req.url.split("?")[0].rstrip("/") == HOST + "/__casca":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML)
    try:
        r = urllib.request.Request(req.url, data=req.post_data_buffer, method=req.method, headers={k: v for k, v in req.headers.items() if k.lower() in ("content-type", "authorization")})
        with urllib.request.urlopen(r, context=CTX, timeout=180) as x:
            body, st, ct = x.read(), x.status, x.headers.get("Content-Type", "text/html")
    except urllib.error.HTTPError as e:
        body, st, ct = e.read(), e.code, e.headers.get("Content-Type", "text/plain")
    except Exception as e:
        body, st, ct = str(e).encode(), 599, "text/plain"
    route.fulfill(status=st, body=body, headers={"content-type": ct, "access-control-allow-origin": "*"})


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=False, args=["--start-maximized"])
    pg = b.new_page(no_viewport=True)
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__casca", timeout=60000)
    try:
        pg.wait_for_event("close", timeout=0)
    finally:
        b.close()
