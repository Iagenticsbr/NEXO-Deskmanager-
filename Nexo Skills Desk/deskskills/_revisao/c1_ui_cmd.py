"""UI: menu de comandos de barra (autocompletar) + /rfq navegando a casca. Reusa a montagem do t_shell3."""
import sys, json, base64, time, hmac, hashlib, ssl, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
role = "master"
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1366, 768)
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
SECRET = open("nx_secret.txt").read().strip()
EMAIL = "ronaldo.bueno@iagentics.com.br"
NOME = "Ronaldo Bueno"
PERF = ["solicitante", "comprador", "gestor", "master"]


def sign(email, nome):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


frames = json.load(open("nx_frames.json"))
NX = {"nome": NOME, "email": EMAIL, "op": "4", "perfis": PERF, "frames": frames, "ctx": sign(EMAIL, NOME)}
nx_b64 = base64.b64encode(json.dumps(NX, ensure_ascii=False).encode()).decode()
tpl = open("live/8238_form_template_new.html", encoding="utf-8").read()
for k, v in {"__USER_NAME_HTML__": "T", "__USER_EMAIL_HTML__": "t@x.com", "__USER_NAME_ATTR__": "T", "__USER_EMAIL_ATTR__": "t@x.com", "__CLIENT_NAME_ATTR__": "C", "__USER_COSTCENTER_ATTR__": "CC", "__MAESTRO_URL_JSON__": '""', "__CONTEXT_TOKEN_JSON__": '""', "__CATEGORIES_JSON__": "[]"}.items():
    tpl = tpl.replace(k, v)
form_b64 = base64.b64encode(tpl.encode()).decode()
SHELL = open("shell_v3.html", encoding="utf-8").read().replace("{{PARSE_MiniApp.nx_b64}}", nx_b64).replace("{{PARSE_MiniApp.form_base64}}", form_b64)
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
    pg = b.new_page(viewport={"width": W, "height": H})
    logs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:200])) if m.type == "error" else None)
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:200]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__shell"); pg.wait_for_timeout(13000)
    # 1) digitar '/' deve abrir o menu de comandos
    pg.fill("#mi", "/")
    pg.wait_for_timeout(500)
    menu_vis = pg.is_visible("#cmdm")
    n_itens = pg.eval_on_selector_all(".cmdi", "els=>els.length")
    print("menu '/' visivel:", menu_vis, "| itens:", n_itens)
    pg.screenshot(path="shots/c1_cmdmenu_%dx%d.png" % (W, H))
    assert menu_vis and n_itens == 5, "menu de comandos nao abriu com 5 itens"
    # 2) filtrar '/rf'
    pg.fill("#mi", "/rf"); pg.wait_for_timeout(400)
    n2 = pg.eval_on_selector_all(".cmdi", "els=>els.map(e=>e.querySelector('b').textContent)")
    print("filtro '/rf':", n2)
    assert n2 == ["/rfq"], n2
    # 3) selecionar com teclado (Enter preenche o composer com '/rfq ')
    pg.press("#mi", "Enter"); pg.wait_for_timeout(300)
    val = pg.input_value("#mi")
    print("apos Enter no menu, composer =", repr(val))
    assert val.strip() == "/rfq", val
    # 4) executar /rfq (sem termo) -> lista de cards no chat (14 RFQs no escopo master)
    pg.fill("#mi", "/rfq ")
    pg.wait_for_timeout(300)
    assert not pg.is_visible("#cmdm"), "menu deveria fechar com espaco"
    pg.press("#mi", "Enter"); pg.wait_for_timeout(10000)
    cards = pg.eval_on_selector_all("#chat .icard", "els=>els.length")
    print("cards de RFQ no chat:", cards)
    pg.screenshot(path="shots/c1_rfq_cards_%dx%d.png" % (W, H))
    assert cards >= 1, "sem cards de RFQ"
    # 5) clicar no 1o card -> navega para o frame rfq (sem menu lateral)
    pg.click("#chat .icard >> nth=0"); pg.wait_for_timeout(6000)
    rfq_on = pg.eval_on_selector("#v_rfq", "e=>e.classList.contains('on')")
    print("frame rfq ativo apos clique no card:", rfq_on)
    pg.screenshot(path="shots/c1_rfq_aberta_%dx%d.png" % (W, H))
    assert rfq_on, "frame rfq nao ativou"
    print("CONSOLE:", "\n".join(logs) or "sem erros")
    assert not logs, "erros de console: %s" % logs
    b.close()
print("UI OK")
