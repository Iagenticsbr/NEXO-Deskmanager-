"""UI da Sala de Comando (8704) com as abas novas. Serve a pagina local; Historicos roda no backend LOCAL (dados vivos, leitura);
Dashboards/Resumo vao ao endpoint real. Uso: python r7_ui_test.py [W H]"""
import sys, json, time, hmac, hashlib, base64, ssl, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
import r7_hist_backend as r7
import r7_hist_front as fr

W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1366, 768)
PAGE = fr.patch(open("live/8704_page_0810.html", encoding="utf-8").read())
HOST_T = "ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET, MASTERS = C["CST_NX_SECRET"], C["CST_NX_MASTERS"]
ME = MASTERS.split(",")[0].strip()


def sign(email, nome="X"):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 900}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


CTX = sign(ME)
sslc = ssl.create_default_context()
calls = []


def local_hist(dias):
    mem = {"BEGIN_init": {"acao": "Historicos", "dias": dias, "ctx": CTX}, "PARSE_ConfigNX": {"nx_secret": SECRET, "nx_masters": MASTERS}, "PARSE_Authorization": {"Authorization": tok}}
    g = {"memoria": mem}
    exec(r7.HISTORICOS.split("\n", 1)[1], g)
    return g["resultado"]


def handler(route, request):
    cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*"}
    if request.method == "OPTIONS":
        return route.fulfill(status=204, headers=cors)
    if request.url.startswith("https://nexo.test/"):
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=PAGE)
    if HOST_T in request.url and request.method == "POST":
        body = json.loads(request.post_data or "{}")
        calls.append(body.get("acao"))
        if body.get("acao") == "Historicos":
            r = local_hist(int(body.get("dias") or 0))
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(r), headers=cors)
        try:
            req = urllib.request.Request(request.url, data=request.post_data_buffer, method="POST", headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, context=sslc, timeout=90) as r:
                return route.fulfill(status=r.status, body=r.read(), content_type="application/json", headers=cors)
        except urllib.error.HTTPError as e:
            return route.fulfill(status=e.code, body=e.read(), headers=cors)
    return route.continue_()


with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    ctx = b.new_context(viewport={"width": W, "height": H}, accept_downloads=True)
    pg = ctx.new_page()
    logs = []
    pg.on("console", lambda m: logs.append("[%s] %s" % (m.type, m.text[:200])) if m.type == "error" else None)
    pg.on("pageerror", lambda e: logs.append("[PAGEERROR] %s" % str(e)[:200]))
    pg.add_init_script("window.NX_CTX=%s" % json.dumps({"ctx": CTX}))
    pg.route("**/*", handler)
    pg.goto("https://nexo.test/sala")
    pg.wait_for_timeout(6000)
    tabs = pg.eval_on_selector_all("[role=tab]", "els=>els.map(e=>e.textContent)")
    print("abas:", tabs)
    assert "Histórico de RFQs" in tabs and "Histórico de RCs" in tabs and "Histórico de Spend" in tabs, tabs
    # --- RFQs
    pg.click("#t_hrfq"); pg.wait_for_timeout(4000)
    n = pg.eval_on_selector_all("#hr_body tr.hrow", "e=>e.length")
    print("RFQs linhas:", n, "|", pg.inner_text("#hr_n"))
    assert n > 0 and "Historicos" in calls
    pg.screenshot(path="shots/r7_hist_rfq_%dx%d.png" % (W, H))
    pg.fill("#hr_q", "monitor"); pg.wait_for_timeout(300)
    n2 = pg.eval_on_selector_all("#hr_body tr.hrow", "e=>e.length")
    print("busca 'monitor':", n2)
    assert 0 < n2 < n
    pg.fill("#hr_q", "zzzz-nada"); pg.wait_for_timeout(300)
    assert pg.eval_on_selector_all("#hr_body tr.hrow", "e=>e.length") == 0
    pg.fill("#hr_q", ""); pg.select_option("#hr_s", "fechada"); pg.wait_for_timeout(300)
    nf = pg.eval_on_selector_all("#hr_body tr.hrow", "e=>e.length")
    print("filtro fechadas:", nf)
    assert 0 < nf < n
    pg.click("#hr_body tr.hrow .lnkb >> nth=0"); pg.wait_for_timeout(300)
    assert pg.eval_on_selector_all("#hr_body tr.hdet", "e=>e.length") == 1, "detalhe nao abriu"
    pg.screenshot(path="shots/r7_hist_rfq_detalhe_%dx%d.png" % (W, H))
    pg.click("#hr_th button >> nth=7"); pg.wait_for_timeout(200)  # ordena
    with pg.expect_download(timeout=8000) as dl:
        pg.click("#p_hrfq .hfil .btn")
    print("CSV RFQ:", dl.value.suggested_filename)
    # --- RCs
    pg.click("#t_hrc"); pg.wait_for_timeout(500)
    nrc = pg.eval_on_selector_all("#hc_body tr.hrow", "e=>e.length")
    print("RCs linhas:", nrc)
    assert nrc > 0
    pg.fill("#hc_q", "notebook"); pg.wait_for_timeout(300)
    print("busca RC 'notebook':", pg.eval_on_selector_all("#hc_body tr.hrow", "e=>e.length"))
    pg.fill("#hc_q", ""); pg.click("#hc_body tr.hrow .lnkb >> nth=0"); pg.wait_for_timeout(300)
    assert pg.eval_on_selector_all("#hc_body tr.hdet", "e=>e.length") == 1
    pg.screenshot(path="shots/r7_hist_rc_%dx%d.png" % (W, H))
    # --- Spend
    pg.click("#t_hsp"); pg.wait_for_timeout(500)
    print("spend KPIs:", pg.eval_on_selector_all("#hs_kp .k", "e=>e.map(x=>x.innerText.replace(/\\n/g,': '))"))
    print("meses:", pg.eval_on_selector_all("#hs_mes .mrow", "e=>e.length"), "| OCs:", pg.eval_on_selector_all("#hs_body tr.hrow", "e=>e.length"))
    pg.screenshot(path="shots/r7_hist_spend_%dx%d.png" % (W, H), full_page=True)
    # --- trocar periodo recarrega
    before = calls.count("Historicos")
    pg.click("#seg button >> nth=0"); pg.wait_for_timeout(5000)
    print("recarga ao trocar periodo (30d):", calls.count("Historicos") - before, "| OCs agora:", pg.eval_on_selector_all("#hs_body tr.hrow", "e=>e.length"))
    assert calls.count("Historicos") > before
    # abas antigas continuam
    pg.click("#t_geral"); pg.wait_for_timeout(300)
    assert pg.is_visible("#p_geral")
    print("CONSOLE:", "\n".join(logs) or "sem erros")
    assert not logs, logs
    b.close()
print("UI 8704 OK")
