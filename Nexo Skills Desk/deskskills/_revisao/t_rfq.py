import sys, re, urllib.request, urllib.error, ssl
from playwright.sync_api import sync_playwright
SHELL = open("live/8238__PARSE_External_MiniApp.txt", encoding="utf-8").read().replace("{{PARSE_MiniApp.form_base64}}", "")
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
ctx = ssl.create_default_context()
def handler(route, request):
    url = request.url
    if url.rstrip("/") == HOST + "/__shell":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=SHELL)
    try:
        req = urllib.request.Request(url, data=request.post_data_buffer, method=request.method, headers={k: v for k, v in request.headers.items() if k.lower() in ("content-type", "authorization")})
        with urllib.request.urlopen(req, context=ctx, timeout=90) as r:
            body = r.read(); st = r.status; ct = r.headers.get("Content-Type", "text/html")
    except urllib.error.HTTPError as e:
        body = e.read(); st = e.code; ct = e.headers.get("Content-Type", "text/plain")
    except Exception as e:
        body = str(e).encode(); st = 599; ct = "text/plain"
    route.fulfill(status=st, body=body, headers={"content-type": ct, "access-control-allow-origin": "*"})
W, H = int(sys.argv[1]), int(sys.argv[2])
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": W, "height": H})
    logs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:250])))
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:250]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__shell"); pg.wait_for_timeout(1500)
    pg.evaluate("navegar(1, null)"); pg.wait_for_timeout(9000)
    fr = pg.frame_locator("#frame_1")
    n = fr.locator(".rfq-card").count()
    print("cards RFQ:", n)
    pg.screenshot(path="shots/rfq_%dx%d.png" % (W, H))
    if n:
        fr.locator(".rfq-card").first.click(); pg.wait_for_timeout(6000)
        pg.screenshot(path="shots/rfq_dossie_%dx%d.png" % (W, H))
        print("dossie aberto; abas:", fr.locator(".tab, .tabs button, [onclick*=tab]").count())
    print("\n".join(logs[:30]))
    b.close()
