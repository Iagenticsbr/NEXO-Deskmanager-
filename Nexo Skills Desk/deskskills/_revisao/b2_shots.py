import sys, json, base64, urllib.request, urllib.error, ssl, time, hmac, hashlib
from playwright.sync_api import sync_playwright
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
SECRET = open("nx_secret.txt").read().strip()
W = int(sys.argv[1]) if len(sys.argv) > 1 else 1366
Hh = int(sys.argv[2]) if len(sys.argv) > 2 else 768
RFQ = sys.argv[3] if len(sys.argv) > 3 else "RFQ-4B92BC3119774040-01"
EMAIL = "ronaldo.bueno@iagentics.com.br"; NOME = "Ronaldo Bueno"
PERF = ["solicitante", "comprador", "gestor", "master"]
ALLOW = {"alc": "comprador", "rfq": "comprador", "spend": "comprador", "apr": "gestor", "adm": "master", "cfg": "master", "torre": "master", "mia": "solicitante", "minhas": "solicitante", "ausencia": "gestor", "destravar": "superaprovador"}
def sign(e, n):
    part = base64.urlsafe_b64encode(json.dumps({"e": e, "n": n, "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
frames = {k: v for k, v in json.load(open("nx_frames.json")).items() if ALLOW[k] in PERF or k == "destravar"}
NX = {"nome": NOME, "email": EMAIL, "op": "4", "perfis": PERF, "frames": frames, "ctx": sign(EMAIL, NOME)}
nx_b64 = base64.b64encode(json.dumps(NX, ensure_ascii=False).encode()).decode()
SHELL = open("shell_v3.html", encoding="utf-8").read().replace("{{PARSE_MiniApp.nx_b64}}", nx_b64).replace("{{PARSE_MiniApp.form_base64}}", base64.b64encode(b"<html><body>form</body></html>").decode())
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
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": W, "height": Hh})
    logs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:200])) if m.type == "error" else None)
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:200]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__shell"); pg.wait_for_timeout(6000)
    if W <= 900:
        pg.click("#bm"); pg.wait_for_timeout(400)
    pg.click('.ni[data-id="rfq"]'); pg.wait_for_timeout(7000)
    fr = pg.frame_locator("#v_rfq")
    # open the dossie via JS inside the frame
    frame = [f for f in pg.frames if f.name == "v_rfq" or (f.url and "8195" in f.url)]
    tgt = None
    for f in pg.frames:
        try:
            if f.evaluate("typeof abrirDossie==='function'"):
                tgt = f; break
        except Exception:
            pass
    if not tgt:
        print("frame com abrirDossie nao encontrado; frames:", [f.name for f in pg.frames]); b.close(); sys.exit(1)
    tgt.evaluate("rfq=>abrirDossie(rfq)", RFQ); pg.wait_for_timeout(5000)
    tgt.evaluate("()=>tab('mapa')"); pg.wait_for_timeout(9000)
    pg.screenshot(path="shots/b2_mapa_%dx%d.png" % (W, Hh), full_page=(W > 900))
    tgt.evaluate("()=>tab('oc')"); pg.wait_for_timeout(7000)
    pg.screenshot(path="shots/b2_selecao_%dx%d.png" % (W, Hh), full_page=(W > 900))
    print("CONSOLE ERRORS:", logs[:20] or "nenhum")
    b.close()
print("done")
