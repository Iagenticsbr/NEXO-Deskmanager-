# -*- coding: utf-8 -*-
"""Screenshots da Sala de Comando (8704) com NX_CTX de master. Carrega o HTML servido pela lambda real
(acao vazia -> Page_Html) e injeta window.NX_CTX antes do script. Roteia a lambda real.
Captura 1366x768 e 390x800 em todas as abas. uso: python dash_shots.py"""
import sys, json, base64, hmac, hashlib, time, ssl, urllib.request, urllib.error
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
from playwright.sync_api import sync_playwright

HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
URL = HOST + "/?token=iagentics.8704.KYorlNXSRz9PTKmj2ZcdiL4veOXCJcIys3xWJZYVh966nCFTsGnUdpWENUMlASVQ&get=true"
CTX = ssl.create_default_context()

TOKEN = login()
d = json.loads(api_post(TOKEN, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
f = json.loads(d["TMaestro"]["Fluxo"])
CST = {c["key"]: c["value"] for c in f["constants"]}
SECRET = str(CST["CST_NX_SECRET"]); MASTER = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()][0]

def sign(email, nome="Ronaldo Bueno", ttl=3600):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig

NX = {"nome": "Ronaldo Bueno", "email": MASTER, "op": "4", "perfis": ["master"], "ctx": sign(MASTER)}
INIT = "window.NX_CTX=" + json.dumps(NX, ensure_ascii=False) + ";"

TABS = ["geral", "uso", "saving", "neg", "est"]

def handler(route, request):
    url = request.url
    try:
        req = urllib.request.Request(url, data=request.post_data_buffer, method=request.method,
                                     headers={k: v for k, v in request.headers.items() if k.lower() in ("content-type", "authorization")})
        with urllib.request.urlopen(req, context=CTX, timeout=120) as r:
            body, st, ct = r.read(), r.status, r.headers.get("Content-Type", "text/html")
    except urllib.error.HTTPError as e:
        body, st, ct = e.read(), e.code, e.headers.get("Content-Type", "text/plain")
    except Exception as e:
        body, st, ct = str(e).encode(), 599, "text/plain"
    route.fulfill(status=st, body=body, headers={"content-type": ct, "access-control-allow-origin": "*"})

logs = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for W, H in [(1366, 768), (390, 800)]:
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.on("pageerror", lambda e: logs.append("[PAGEERROR %dx%d] %s" % (W, H, str(e)[:200])))
        pg.on("console", lambda m: logs.append("[console.error] %s" % m.text[:200]) if m.type == "error" else None)
        pg.add_init_script(INIT)
        pg.route(HOST + "/**", handler)
        pg.goto(URL)
        pg.wait_for_timeout(2000)
        if W == 1366:
            open(r"C:\Users\Bueno\Documents\deskskills\_revisao\dash_loaded_out.txt", "w", encoding="utf-8").write(pg.content()[:2000])
        try:
            pg.wait_for_selector('[role=tab][data-tab="geral"]', timeout=15000)
        except Exception as e:
            logs.append("[no-tabs %dx%d] %s" % (W, H, str(e)[:120]))
            pg.screenshot(path="shots/dash_FAIL_%dx%d.png" % (W, H))
            pg.close(); continue
        pg.wait_for_timeout(6000)  # espera Dashboards + Resumo
        for t in TABS:
            pg.click('[role=tab][data-tab="%s"]' % t)
            pg.wait_for_timeout(900)
            pg.screenshot(path="shots/dash_%s_%dx%d.png" % (t, W, H))
        pg.close()
    b.close()

open(r"C:\Users\Bueno\Documents\deskskills\_revisao\dash_shots_out.txt", "w", encoding="utf-8").write("\n".join(logs) or "sem erros JS")
print("screenshots OK; erros JS:", len(logs))
