"""Teste integrado: casca v4 + formulario v2 + backends locais (MiaComando v2 / MiaAgente, dados vivos, leitura).
Uso: python r11_shell_test.py [W H] [--shell arq] [--form arq]"""
import sys, json, base64, time, hmac, hashlib, ssl, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import r5_comandos_backend as r5
import r8_agent_backend as r8

args = [a for a in sys.argv[1:] if not a.startswith("--")]
W, H = (int(args[0]), int(args[1])) if len(args) > 1 else (1366, 800)
SHELL_F = sys.argv[sys.argv.index("--shell") + 1] if "--shell" in sys.argv else "shell_v4.html"
FORM_F = sys.argv[sys.argv.index("--form") + 1] if "--form" in sys.argv else "r10_form_v2.html"
MOBILE = W <= 600
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET, MASTERS = C["CST_NX_SECRET"], C["CST_NX_MASTERS"]
EMAIL = MASTERS.split(",")[0].strip()
CATS = json.loads(base64.b64decode(C["CST_AUTOCAT_MAP_B64"]).decode())
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())


def sign(email=EMAIL, nome="Ronaldo Bueno"):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 3000}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


CTX = sign()
PERF = ["solicitante", "comprador", "gestor", "master"]
NX = {"nome": "Ronaldo Bueno", "email": EMAIL, "op": "4", "perfis": PERF, "frames": FR, "ctx": CTX}
nx_b64 = base64.b64encode(json.dumps(NX, ensure_ascii=False).encode()).decode()
tpl = open(FORM_F, encoding="utf-8").read()
for k, v in {"__USER_NAME_HTML__": "Ronaldo Bueno", "__USER_EMAIL_HTML__": "r@x.com", "__USER_NAME_ATTR__": "Ronaldo Bueno", "__USER_EMAIL_ATTR__": "r@x.com", "__CLIENT_NAME_ATTR__": "Cli",
             "__USER_COSTCENTER_ATTR__": "", "__MAESTRO_URL_JSON__": json.dumps("https://stub.test/m"), "__CONTEXT_TOKEN_JSON__": '"tok"', "__CATEGORIES_JSON__": json.dumps(CATS, ensure_ascii=False)}.items():
    tpl = tpl.replace(k, v)
form_b64 = base64.b64encode(tpl.encode()).decode()
SHELL = open(SHELL_F, encoding="utf-8").read().replace("{{PARSE_MiniApp.nx_b64}}", nx_b64).replace("{{PARSE_MiniApp.form_base64}}", form_b64)
assert "{{" not in SHELL
sslc = ssl.create_default_context()
calls = []


def local(code, bt, key):
    mem = {"BEGIN_init": bt, "PARSE_Config28": {"nx_secret": SECRET, "nx_masters": MASTERS}, "PARSE_Authorization": {"Authorization": tok}}
    g = {"memoria": mem}
    exec(code.split("\n", 1)[1], g)
    return g["resultado"]


def handler(route, request):
    cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*"}
    if request.method == "OPTIONS":
        return route.fulfill(status=204, headers=cors)
    url = request.url
    if url.split("?")[0].rstrip("/") == HOST + "/__shell":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=SHELL)
    if url.startswith("https://stub.test/"):
        b = json.loads(request.post_data or "{}")
        c = b.get("case")
        r = {"ok": True}
        if c == "listar_aprovadores":
            r = {"ok": True, "aprovadores": [], "obrigatorio": False}
        elif c == "buscar_catalogo":
            r = {"ok": True, "resultados": []}
        elif c == "listar_rascunhos":
            r = {"ok": True, "rascunhos": []}
        elif c == "listar_centros_custo":
            r = {"ok": True, "tem_hierarquia": False, "centros": []}
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(r), headers=cors)
    if request.method == "POST" and url.startswith(HOST):
        try:
            body = json.loads(request.post_data or "{}")
        except Exception:
            body = {}
        ac = body.get("acao")
        if ac in ("MiaComando", "MiaAgente") and "--live" not in sys.argv:
            calls.append(ac)
            code, key = (r5.COMANDO2, "cmd_json") if ac == "MiaComando" else (r8.AGENTE, "agente_json")
            bt = dict(body)
            r = local(code, bt, key)
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(r), headers=cors)
    try:
        req = urllib.request.Request(url, data=request.post_data_buffer, method=request.method, headers={k: v for k, v in request.headers.items() if k.lower() in ("content-type", "authorization")})
        with urllib.request.urlopen(req, context=sslc, timeout=120) as r:
            body = r.read(); st = r.status; ct = r.headers.get("Content-Type", "text/html")
    except urllib.error.HTTPError as e:
        body = e.read(); st = e.code; ct = e.headers.get("Content-Type", "text/plain")
    except Exception as e:
        body = str(e).encode(); st = 599; ct = "text/plain"
    route.fulfill(status=st, body=body, headers={"content-type": ct, "access-control-allow-origin": "*"})


def ask(pg, inp, q, wait=60000):
    n0 = pg.eval_on_selector_all(".msg.m .bub", "e=>e.length")
    pg.fill(inp, q); pg.press(inp, "Enter")
    pg.wait_for_function("document.querySelectorAll('.dots').length===0 && document.querySelectorAll('.msg.m .bub').length>%d" % 0, timeout=wait)
    pg.wait_for_timeout(500)


def tag(s):
    return "shots/r11_%s_%dx%d.png" % (s, W, H)


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": W, "height": H})
    logs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:200])) if m.type == "error" else None)
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:200]))
    pg.route("**/*", handler)
    pg.goto(HOST + "/__shell"); pg.wait_for_timeout(9000)
    # --- Home
    assert pg.is_hidden("#mfab"), "FAB deveria ficar oculto na Home"
    print("home: FAB oculto OK | cards de insight:", pg.locator(".icard[data-n]").count())
    pg.fill("#mi", "/"); pg.wait_for_timeout(300)
    print("menu '/':", pg.eval_on_selector_all("#cmdm .cmdi b", "e=>e.map(x=>x.textContent)"))
    assert pg.locator("#cmdm .cmdi").count() == 8
    pg.fill("#mi", "/mia s"); pg.wait_for_timeout(300)
    assert pg.eval_on_selector_all("#cmdm .cmdi b", "e=>e.map(x=>x.textContent)") == ["/mia spend"]
    pg.fill("#mi", "/rc"); pg.press("#mi", "Enter"); pg.wait_for_timeout(300)   # escolhe do menu -> '/rc '
    pg.press("#mi", "Enter")
    pg.wait_for_selector("#chat .msg.m .tbl", timeout=60000); pg.wait_for_timeout(800)
    rows = pg.eval_on_selector_all("#chat .msg.m .tbl tbody tr", "e=>e.length")
    print("/rc lista: linhas", rows)
    assert rows >= 5
    pg.screenshot(path=tag("home_rc_lista"))
    first_rc = pg.eval_on_selector("#chat .msg.m .tbl tbody tr button.lnk2", "e=>e.textContent")
    pg.click("#chat .msg.m .tbl tbody tr button.lnk2 >> nth=0"); pg.wait_for_selector("#chat .stc", timeout=60000); pg.wait_for_timeout(600)
    print("/rc %s -> card de status; titulo:" % first_rc, pg.inner_text("#chat .stc .h").replace("\n", " | "))
    pg.screenshot(path=tag("home_rc_status"))
    pg.fill("#mi", "/rfq %s" % first_rc); pg.press("#mi", "Enter"); pg.wait_for_function("document.querySelectorAll('#chat .stc').length>=2 || document.querySelectorAll('#chat .msg.m .bub').length>=4", timeout=60000); pg.wait_for_timeout(800)
    print("/rfq <RC>: blocos status:", pg.locator("#chat .stc").count())
    pg.fill("#mi", "/mia spend"); pg.press("#mi", "Enter"); pg.wait_for_selector("#chat .chart", timeout=60000); pg.wait_for_timeout(800)
    print("/mia spend: graficos:", pg.locator("#chat .chart").count(), "| kpis:", pg.locator("#chat .kpr .kpi").count(), "| svg:", pg.locator("#chat .chart svg").count())
    assert pg.locator("#chat .chart").count() >= 3 and pg.locator("#chat .kpr .kpi").count() >= 4
    pg.evaluate("document.getElementById('hs').scrollTop=document.getElementById('hs').scrollHeight")
    pg.screenshot(path=tag("home_spend"))
    # --- Agente (IA) na Home
    ask(pg, "#mi", "me mostre um grafico de linha do valor solicitado por mes")
    print("agente grafico -> charts:", pg.locator("#chat .chart").count(), "| resposta:", pg.locator("#chat .msg.m .bub").last.inner_text()[:140].replace("\n", " "))
    # --- Navega: popup acompanha
    if MOBILE:
        pg.click("#bm")
    pg.click('.ni[data-id="minhas"]'); pg.wait_for_timeout(2500)
    assert pg.is_visible("#mfab"), "FAB deveria aparecer fora da Home"
    pg.click("#mfab"); pg.wait_for_timeout(500)
    assert pg.is_visible("#mpop")
    n_pop = pg.eval_on_selector_all("#mpchat .msg", "e=>e.length")
    print("popup aberto em 'Minhas requisicoes'; mensagens herdadas da Home:", n_pop, "| subtitulo:", pg.inner_text("#mptela"))
    assert n_pop >= 8
    pg.screenshot(path=tag("popup_minhas"))
    pg.fill("#mpi", "/ajuda"); pg.press("#mpi", "Enter"); pg.wait_for_timeout(300)
    pg.press("#mpi", "Enter") if pg.is_visible("#mpcmd") else None
    pg.wait_for_timeout(2500)
    ask(pg, "#mpi", "qual o status da cotacao da RC %s?" % first_rc)
    print("popup agente: blocos stc:", pg.locator("#mpchat .stc").count())
    # --- RC: popup abre e preenche
    if MOBILE:
        pg.click("#mpx"); pg.click("#bm")
    pg.click('.ni[data-id="rc"]'); pg.wait_for_timeout(3000)
    if MOBILE and pg.is_hidden("#mpop"):
        pg.click("#mfab"); pg.wait_for_timeout(300)
    assert pg.is_visible("#mpop"), "popup deveria persistir na tela da RC"
    assert pg.is_visible("#mfab")
    pg.screenshot(path=tag("rc_com_popup"))
    ask(pg, "#mpi", "quero comprar 10 cadeiras de escritorio para o setor de TI, urgente, para dia 25/10", wait=90000)
    pg.wait_for_timeout(2500)
    fr = pg.frame_locator("#v_rc")
    item = fr.locator(".f-item").first.input_value(); qtd = fr.locator(".f-qtd").first.input_value(); urg = fr.locator("#urgencia").input_value(); dt = fr.locator("#data_necessidade").input_value()
    print("form preenchido pela MIA: item=%r qtd=%r urg=%r data=%r | cur=%s" % (item, qtd, urg, dt, pg.evaluate("cur")))
    assert item and urg in ("alta", "critica") and dt.startswith("2026-10-25"), "form nao foi preenchido"
    pg.screenshot(path=tag("rc_preenchido"))
    if MOBILE and pg.is_hidden("#mpop"):
        pg.screenshot(path=tag("rc_preenchido_mobile")); pg.click("#mfab"); pg.wait_for_timeout(300)
    ask(pg, "#mpi", "troque a quantidade para 25", wait=90000); pg.wait_for_timeout(2000)
    qtd2 = fr.locator(".f-qtd").first.input_value(); item2 = fr.locator(".f-item").first.input_value()
    print("apos 'troque a quantidade para 25': qtd=%r item=%r" % (qtd2, item2))
    assert qtd2 == "25" and item2 == item
    pg.screenshot(path=tag("rc_ajustado"))
    # popup persiste apos recarregar? (sessionStorage) - fecha e reabre
    if MOBILE and pg.is_hidden("#mpop"):
        pg.click("#mfab"); pg.wait_for_timeout(300)
    pg.click("#mpx"); pg.wait_for_timeout(200); assert pg.is_hidden("#mpop")
    pg.click("#mfab"); pg.wait_for_timeout(200); assert pg.is_visible("#mpop")
    print("chamadas locais ao backend:", {k: calls.count(k) for k in set(calls)})
    print("CONSOLE:", "\n".join(logs) or "sem erros")
    assert not logs, logs
    b.close()
print("SHELL V4 OK")
