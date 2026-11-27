"""Harness: shell NOVO (shell_new.html) com perfil simulado. uso: t_shell2.py perfil W H [tag] [--itens a,b]"""
import sys, json, base64, re, urllib.request, urllib.error, ssl
from playwright.sync_api import sync_playwright
role, W, H = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
tag = sys.argv[4] if len(sys.argv) > 4 and not sys.argv[4].startswith("--") else "sh"
only = None
if "--itens" in sys.argv: only = sys.argv[sys.argv.index("--itens") + 1].split(",")
SRC = sys.argv[sys.argv.index("--src") + 1] if "--src" in sys.argv else "shell_new.html"
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
ALLOW = {"alc": "comprador", "rfq": "comprador", "spend": "comprador", "apr": "gestor", "adm": "master", "cfg": "master", "torre": "master"}
PERF = {"solicitante": ["solicitante"], "gestor": ["solicitante", "gestor"], "comprador": ["solicitante", "comprador"], "master": ["solicitante", "comprador", "gestor", "master"]}[role]
frames = {k: v for k, v in json.load(open("nx_frames.json")).items() if ALLOW[k] in PERF}
NX = {"nome": "Ronaldo Bueno" if role == "master" else "Usuário Teste", "email": "teste@x.com", "op": "4", "perfis": PERF, "frames": frames, "ctx": "TESTCTX"}
nx_b64 = base64.b64encode(json.dumps(NX, ensure_ascii=False).encode()).decode()
tpl = open("live/8238_form_template.html", encoding="utf-8").read()
for k, v in {"__USER_NAME_HTML__": "Teste", "__USER_EMAIL_HTML__": "t@x.com", "__USER_NAME_ATTR__": "Teste", "__USER_EMAIL_ATTR__": "t@x.com", "__CLIENT_NAME_ATTR__": "Cli", "__USER_COSTCENTER_ATTR__": "CC", "__MAESTRO_URL_JSON__": '""', "__CONTEXT_TOKEN_JSON__": '""', "__CATEGORIES_JSON__": "[]"}.items():
    tpl = tpl.replace(k, v)
form_b64 = base64.b64encode(tpl.encode()).decode()
SHELL = open(SRC, encoding="utf-8").read().replace("{{PARSE_MiniApp.nx_b64}}", nx_b64).replace("{{PARSE_MiniApp.form_base64}}", form_b64)
assert "{{" not in SHELL
ctx = ssl.create_default_context()
def handler(route, request):
    url = request.url
    if url.split("?")[0].rstrip("/") == HOST + "/__shell":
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
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": W, "height": H})
    logs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:220])) if m.type in ("error",) else None)
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:220]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__shell"); pg.wait_for_timeout(5000)
    pg.screenshot(path="shots/%s_%s_home_%dx%d.png" % (tag, role, W, H))
    items = pg.eval_on_selector_all(".ni", "els=>els.map(e=>e.dataset.id)")
    print("menu visivel:", items)
    if W > 900:
        pg.click("#bm"); pg.wait_for_timeout(500)
        pg.screenshot(path="shots/%s_%s_colapsado_%dx%d.png" % (tag, role, W, H))
        pg.click("#bm"); pg.wait_for_timeout(300)
    else:
        pg.click("#bm"); pg.wait_for_timeout(500)
        pg.screenshot(path="shots/%s_%s_drawer_%dx%d.png" % (tag, role, W, H))
        pg.mouse.click(W - 15, H // 2); pg.wait_for_timeout(300)
    for it in items:
        if it == "home" or (only and it not in only): continue
        if W <= 900:
            pg.click("#bm"); pg.wait_for_timeout(250)
        pg.click('.ni[data-id="%s"]' % it); pg.wait_for_timeout(9000 if it in ("alc", "rfq", "spend", "cfg", "torre", "adm", "apr") else 3000)
        pg.screenshot(path="shots/%s_%s_%s_%dx%d.png" % (tag, role, it, W, H))
    print("\n".join(logs[:30]) or "sem erros de console")
    b.close()
