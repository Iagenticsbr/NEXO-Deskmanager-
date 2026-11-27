import sys, urllib.request, urllib.error, ssl
from playwright.sync_api import sync_playwright
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
SHELL = open("live_shell_op4.html", encoding="utf-8").read()
ctx = ssl.create_default_context()
def handler(route, request):
    if request.url.split("?")[0].rstrip("/") == HOST + "/__shell":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=SHELL)
    try:
        req = urllib.request.Request(request.url, data=request.post_data_buffer, method=request.method, headers={k: v for k, v in request.headers.items() if k.lower() in ("content-type", "authorization")})
        with urllib.request.urlopen(req, context=ctx, timeout=90) as r:
            body = r.read(); st = r.status; ct = r.headers.get("Content-Type", "text/html")
    except urllib.error.HTTPError as e:
        body = e.read(); st = e.code; ct = e.headers.get("Content-Type", "text/plain")
    route.fulfill(status=st, body=body, headers={"content-type": ct, "access-control-allow-origin": "*"})
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 1366, "height": 768})
    logs = []
    pg.on("pageerror", lambda e: logs.append(str(e)[:200]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__shell"); pg.wait_for_timeout(2500)
    pg.fill("#mi", "Preciso de 5 monitores para o time financeiro")
    pg.press("#mi", "Enter"); pg.wait_for_timeout(9000)
    pg.screenshot(path="shots/mia_handoff.png")
    fr = pg.frame_locator("#v_rc")
    print("overlay MIA visivel:", fr.locator("#miaOverlay").evaluate("e=>getComputedStyle(e).display"), "| msgs:", fr.locator("#miaMsgs").inner_text()[:200].replace("\n", " / "))
    print(logs or "sem erros")
    b.close()
