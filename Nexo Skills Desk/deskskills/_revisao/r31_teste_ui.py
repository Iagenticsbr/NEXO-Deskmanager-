# -*- coding: utf-8 -*-
"""R31 teste de interface (local, SO LEITURA): abre o HTML do RFQ Agent (original ou com o patch R31) num Chrome headless,
com os dados REAIS do iagentics (so as acoes de leitura passam; qualquer outra acao e bloqueada e registrada).
Abre um dossie real, confere cabecalho, abas e Anterior/Proximo, tira prints em 1366 e 390.
Uso: python r31_teste_ui.py [original|r31] [RFQ opcional]"""
import sys, os, json, base64, time, hmac, hashlib, urllib.request, urllib.error, ssl
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__)); os.chdir(AQUI)
MODO = sys.argv[1] if len(sys.argv) > 1 else "r31"
RFQ = sys.argv[2] if len(sys.argv) > 2 else ""
ARQ = "r31_live/iagentics_8195__PARSE_Page_Html%s" % {"r31": "_R31.html", "r32": "_R32.html"}.get(MODO, ".txt")
HTML = open(ARQ, encoding="utf-8").read()
LAMBDA = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
FAKE = "https://teste-r31.local"
LEITURA = {"Listar", "Dossie", "MapaMatriz", "ListarOperadoresDisponiveis", "ListarTemplatesSetup"}
SECRET = open("nx_secret.txt").read().strip()
EMAIL, NOME = "ronaldo.bueno@iagentics.com.br", "Ronaldo Bueno"


def sign(e, n):
    part = base64.urlsafe_b64encode(json.dumps({"e": e, "n": n, "x": int(time.time()) + 3600}, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")


BLOQ, PASS = [], []
ctx = ssl.create_default_context()


def proxy(route, request):
    if request.method == "OPTIONS":
        return route.fulfill(status=204, headers={"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "POST,GET"})
    try:
        acao = (json.loads(request.post_data or "{}") or {}).get("acao", "")
    except Exception:
        acao = "?"
    if acao not in LEITURA:
        BLOQ.append(acao)
        return route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=json.dumps({"ok": "N", "erro": "bloqueado no teste (%s)" % acao}))
    PASS.append(acao)
    req = urllib.request.Request(request.url, data=request.post_data_buffer, method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=120) as r:
            body, st = r.read(), r.status
    except urllib.error.HTTPError as e:
        body, st = e.read(), e.code
    route.fulfill(status=st, body=body, headers={"content-type": "application/json", "access-control-allow-origin": "*"})


CHECK = r"""() => {
  const vis = e => !!e && getComputedStyle(e).display !== 'none' && e.offsetParent !== null;
  const tabs = [...document.querySelectorAll('#ov_dossie .tab')].map(b => b.dataset.tab + (b.classList.contains('ativa') ? '*' : ''));
  const r = document.getElementById('d_resumo');
  const lbls = r ? [...r.querySelectorAll('.rlbl')].map(x => x.textContent) : null;
  const corpos = [...document.querySelectorAll('#ov_dossie .tab-body')].filter(vis).map(x => x.id);
  const bA = document.getElementById('btn_etapa_anterior'), bP = document.getElementById('btn_etapa_proximo');
  return {tabs, resumo_labels: lbls, resumo_txt: r ? r.innerText.slice(0, 600) : null, corpos_visiveis: corpos,
          anterior_desab: bA && bA.disabled, proximo: bP && bP.textContent, sem_tb_rc: !document.getElementById('tb_rc'),
          rolagem_h: document.documentElement.scrollWidth > window.innerWidth + 1};
}"""

res = {"modo": MODO}
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    for W, H in ((1366, 800), (390, 800)):
        pg = b.new_page(viewport={"width": W, "height": H})
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
        pg.on("console", lambda m: erros.append("console: " + m.text[:200]) if m.type == "error" else None)
        pg.add_init_script("window.NX_CTX={ctx:%s};" % json.dumps(sign(EMAIL, NOME)))
        pg.route(LAMBDA + "/**", proxy)
        pg.route("https://fonts.googleapis.com/**", lambda r, q: r.fulfill(status=200, body=""))
        pg.route(FAKE + "/**", lambda r, q: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
        pg.goto(FAKE + "/rfq"); pg.wait_for_selector(".rfq-card", timeout=90000)
        alvo = RFQ or pg.evaluate("() => (document.querySelector('.rfq-card .code')||{}).textContent || ''").strip()
        pg.evaluate("rfq => abrirDossie(rfq)", alvo)
        pg.wait_for_function("() => typeof DOS!=='undefined' && DOS && DOS.rfq", timeout=90000); pg.wait_for_timeout(1500)
        c0 = pg.evaluate(CHECK)
        pg.screenshot(path="shots/r31_%s_dossie_%d.png" % (MODO, W), full_page=False)
        passos = []
        for _ in range(5):
            pg.click("#btn_etapa_proximo"); pg.wait_for_timeout(500)
            passos.append(pg.evaluate("() => (document.querySelector('#ov_dossie .tab.ativa')||{}).dataset.tab"))
        for _ in range(5):
            pg.click("#btn_etapa_anterior", force=True); pg.wait_for_timeout(300)
        volta = pg.evaluate("() => (document.querySelector('#ov_dossie .tab.ativa')||{}).dataset.tab")
        det = pg.locator("#d_resumo details")
        if det.count():
            det.locator("summary").click(); pg.wait_for_timeout(300)
            pg.screenshot(path="shots/r31_%s_dossie_det_%d.png" % (MODO, W), full_page=False)
        res[W] = {"rfq": alvo, "inicial": c0, "proximo_seq": passos, "apos_5_anteriores": volta, "erros_js": erros}
        pg.close()
    b.close()
res["acoes_reais_lidas"] = sorted(set(PASS)); res["acoes_bloqueadas"] = sorted(set(BLOQ))
print(json.dumps(res, ensure_ascii=False, indent=1))
