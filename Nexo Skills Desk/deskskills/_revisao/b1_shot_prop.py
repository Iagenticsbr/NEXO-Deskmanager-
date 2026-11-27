import sys, json, base64, urllib.request, urllib.error, ssl, time, hmac, hashlib
from playwright.sync_api import sync_playwright
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
SECRET = open("nx_secret.txt").read().strip()
EMAIL, NOME = "ronaldo.bueno@iagentics.com.br", "Ronaldo Bueno"
PERF = ["solicitante", "comprador", "gestor", "master"]
def sign(e, n):
    part = base64.urlsafe_b64encode(json.dumps({"e": e, "n": n, "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
# descobrir uma RFQ com propostas via Listar
tok = login()
d8 = json.loads(api_post(tok, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
CST = {c["key"]: c["value"] for c in json.loads(d8["TMaestro"]["Fluxo"])["constants"]}
FR = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
ctx0 = ssl.create_default_context()
def http(url, p):
    req = urllib.request.Request(url.replace("&get=true",""), data=json.dumps(p).encode(), headers={"Content-Type":"application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=ctx0, timeout=170).read().decode("utf-8","replace"))
D = json.loads(http(FR["rfq"], {"acao":"Listar"})["dados_json"])
alvo = sorted([q for q in D["rfqs"] if q["propostas"]>0], key=lambda q:-q["propostas"])
RFQ = alvo[0]["rfq"] if alvo else D["rfqs"][0]["rfq"]
print("RFQ alvo:", RFQ, "propostas:", (alvo[0]["propostas"] if alvo else 0))
frames = json.load(open("nx_frames.json"))
NX = {"nome": NOME, "email": EMAIL, "op": "4", "perfis": PERF, "frames": frames, "ctx": sign(EMAIL, NOME)}
nx_b64 = base64.b64encode(json.dumps(NX, ensure_ascii=False).encode()).decode()
SHELL = open("shell_v3.html", encoding="utf-8").read().replace("{{PARSE_MiniApp.nx_b64}}", nx_b64).replace("{{PARSE_MiniApp.form_base64}}", base64.b64encode(b"<html><body>form</body></html>").decode())
def handler(route, request):
    url = request.url
    if url.split("?")[0].rstrip("/") == HOST + "/__shell":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=SHELL)
    try:
        req = urllib.request.Request(url, data=request.post_data_buffer, method=request.method, headers={k: v for k, v in request.headers.items() if k.lower() in ("content-type","authorization")})
        with urllib.request.urlopen(req, context=ctx0, timeout=120) as r:
            body=r.read(); st=r.status; cty=r.headers.get("Content-Type","text/html")
    except urllib.error.HTTPError as e:
        body=e.read(); st=e.code; cty=e.headers.get("Content-Type","text/plain")
    except Exception as e:
        body=str(e).encode(); st=599; cty="text/plain"
    route.fulfill(status=st, body=body, headers={"content-type":cty,"access-control-allow-origin":"*"})
W,H=1366,900
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome", headless=True)
    pg=b.new_page(viewport={"width":W,"height":H})
    logs=[]; pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s"%str(e)[:200]))
    pg.route(HOST+"/**", handler)
    pg.goto(HOST+"/__shell"); pg.wait_for_timeout(3000)
    pg.click('.ni[data-id="rfq"]'); pg.wait_for_timeout(8000)
    fr=pg.frame_locator("#v_rfq")
    # abrir dossie da RFQ alvo
    pg.wait_for_timeout(500)
    fr.locator(".rfq-card .code", has_text=RFQ).first.click()
    pg.wait_for_timeout(6000)
    # ir para aba Propostas
    fr.locator('.tab[data-tab="prop"]').click(); pg.wait_for_timeout(2500)
    kpis=fr.locator(".prop-kpi").count(); rows=fr.locator("table.stt tr").count()
    print("prop-kpis:", kpis, "linhas tabela (c/ header):", rows)
    pg.screenshot(path="shots/b1_propostas_tab.png")
    # Ver proposta (primeiro botao disponivel)
    vb=fr.locator("table.stt button", has_text="Ver proposta")
    print("botoes Ver proposta:", vb.count())
    if vb.count():
        vb.first.click(); pg.wait_for_timeout(1500)
        pg.screenshot(path="shots/b1_ver_proposta.png")
    print("\n".join(logs) or "sem erros")
    b.close()
