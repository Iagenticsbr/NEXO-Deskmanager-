"""Abre o shell LIVE (8238) no Chrome real, com proxy para a Lambda, e tira screenshots de cada aba."""
import sys, re, json, urllib.request, urllib.error, ssl
from playwright.sync_api import sync_playwright

SHELL = open("live/8238__PARSE_External_MiniApp.txt", encoding="utf-8").read().replace("{{PARSE_MiniApp.form_base64}}", "")
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
ctx = ssl.create_default_context()
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1366
H = int(sys.argv[2]) if len(sys.argv) > 2 else 800
TAG = sys.argv[3] if len(sys.argv) > 3 else "live"
idxs = [int(x) for x in (sys.argv[4] if len(sys.argv) > 4 else "0,1,5,7").split(",")]

def handler(route, request):
    url = request.url
    if url.rstrip("/") == HOST + "/__shell":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=SHELL)
    try:
        req = urllib.request.Request(url, data=request.post_data_buffer, method=request.method,
                                     headers={k: v for k, v in request.headers.items() if k.lower() in ("content-type", "authorization")})
        with urllib.request.urlopen(req, context=ctx, timeout=90) as r:
            body = r.read(); st = r.status; ct = r.headers.get("Content-Type", "text/html")
    except urllib.error.HTTPError as e:
        body = e.read(); st = e.code; ct = e.headers.get("Content-Type", "text/plain")
    except Exception as e:
        body = str(e).encode(); st = 599; ct = "text/plain"
    route.fulfill(status=st, body=body, headers={"content-type": ct, "access-control-allow-origin": "*"})

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": W, "height": H})
    logs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:300])))
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:300]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__shell")
    pg.wait_for_timeout(3000)
    for i in idxs:
        pg.evaluate("navegar(%d, null)" % i)
        pg.wait_for_timeout(6000)
        pg.screenshot(path="shots/%s_%d_%dx%d.png" % (TAG, i, W, H))
        print("shot", i)
    print("\n".join(logs[:60]))
    b.close()
