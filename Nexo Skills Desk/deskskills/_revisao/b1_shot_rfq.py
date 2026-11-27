import sys, json, base64, urllib.request, urllib.error, ssl, time, hmac, hashlib
from playwright.sync_api import sync_playwright
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
SECRET = open("nx_secret.txt").read().strip()
EMAIL, NOME = "ronaldo.bueno@iagentics.com.br", "Ronaldo Bueno"
PERF = ["solicitante", "comprador", "gestor", "master"]
def sign(e, n):
    part = base64.urlsafe_b64encode(json.dumps({"e": e, "n": n, "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
frames = json.load(open("nx_frames.json"))
NX = {"nome": NOME, "email": EMAIL, "op": "4", "perfis": PERF, "frames": frames, "ctx": sign(EMAIL, NOME)}
nx_b64 = base64.b64encode(json.dumps(NX, ensure_ascii=False).encode()).decode()
tpl = "<html><body>form</body></html>"
SHELL = open("shell_v3.html", encoding="utf-8").read().replace("{{PARSE_MiniApp.nx_b64}}", nx_b64).replace("{{PARSE_MiniApp.form_base64}}", base64.b64encode(tpl.encode()).decode())
ctx = ssl.create_default_context()
def handler(route, request):
    url = request.url
    if url.split("?")[0].rstrip("/") == HOST + "/__shell":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=SHELL)
    try:
        req = urllib.request.Request(url, data=request.post_data_buffer, method=request.method, headers={k: v for k, v in request.headers.items() if k.lower() in ("content-type", "authorization")})
        with urllib.request.urlopen(req, context=ctx, timeout=120) as r:
            body = r.read(); st = r.status; cty = r.headers.get("Content-Type", "text/html")
    except urllib.error.HTTPError as e:
        body = e.read(); st = e.code; cty = e.headers.get("Content-Type", "text/plain")
    except Exception as e:
        body = str(e).encode(); st = 599; cty = "text/plain"
    route.fulfill(status=st, body=body, headers={"content-type": cty, "access-control-allow-origin": "*"})
W, H = 1366, 900
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": W, "height": H})
    logs = []
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:200]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__shell"); pg.wait_for_timeout(3000)
    pg.click('.ni[data-id="rfq"]'); pg.wait_for_timeout(9000)
    fr = pg.frame_locator("#v_rfq")
    cards = fr.locator(".rfq-card").count()
    print("rfq-cards (lista):", cards)
    try:
        fr.locator(".rfq-card").first.scroll_into_view_if_needed(); pg.wait_for_timeout(600)
    except Exception as e:
        print("scroll err", e)
    pg.screenshot(path="shots/b1_rfq_cards_lista.png")
    fr.locator("#vs_kanban").click(); pg.wait_for_timeout(1200)
    kcols = fr.locator(".kan-col").count()
    print("kanban cols:", kcols, "kanban cards:", fr.locator(".kan-col .rfq-card").count())
    pg.screenshot(path="shots/b1_rfq_kanban.png")
    print("\n".join(logs) or "sem erros")
    b.close()
