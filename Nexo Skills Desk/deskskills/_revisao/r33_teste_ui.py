# -*- coding: utf-8 -*-
"""R33 teste de interface (local, SO LEITURA): aba Fornecedores com caixa de convites.
Dados reais do iagentics; so acoes de leitura passam. O convite e BLOQUEADO pelo teste: os itens devem
continuar na caixa com a mensagem de erro (caminho de falha). Prints em 1366 e 390.
Uso: python r33_teste_ui.py [RFQ opcional]"""
import sys, os, json, base64, time, hmac, hashlib, urllib.request, urllib.error, ssl
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__)); os.chdir(AQUI)
RFQ = sys.argv[1] if len(sys.argv) > 1 else ""
HTML = open("r31_live/iagentics_8195__PARSE_Page_Html_R33.html", encoding="utf-8").read()
LAMBDA = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
FAKE = "https://teste-r33.local"
LEITURA = {"Listar", "Dossie", "MapaMatriz", "ListarOperadoresDisponiveis", "ListarTemplatesSetup",
           "Buscar Fornecedor Cadastro", "Buscar Fornecedor IA", "Sugerir Fornecedores", "Consultar CNPJ Cadastro"}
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


ESTADO = r"""() => ({
  caixa: FV.cart.map(c => c.nome + (c.erro ? ' [ERRO]' : '')),
  cnt: (document.querySelector('.fv-cnt')||{}).textContent,
  resultados: document.querySelectorAll('#sug_box .fv-card').length,
  na_caixa_btn: document.querySelectorAll('#sug_box .fv-card.on').length,
  ja_conv: document.querySelectorAll('#sug_box .fv-card.off').length,
  seg_on: (document.querySelector('.fv-seg button.on')||{}).id,
  convidados: document.querySelectorAll('#tb_forn .linha-f').length,
  caixa_top: Math.round(document.getElementById('fv_box').getBoundingClientRect().top),
  rolagem_h: document.documentElement.scrollWidth > window.innerWidth + 1})"""

res = {}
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
        pg.wait_for_selector("#fv_box", timeout=90000); pg.wait_for_timeout(800)
        r = {"rfq": alvo, "vazio": pg.evaluate(ESTADO)}
        pg.screenshot(path="shots/r33_vazio_%d.png" % W)
        # busca no cadastro (leitura real)
        pg.press("#bc_categoria", "Enter")  # categoria da RFQ ja vem preenchida
        pg.wait_for_function("() => document.querySelectorAll('#sug_box .fv-card').length>0 || /Nenhum/.test(el('sug_box').innerText)", timeout=90000)
        btns = pg.locator("#sug_box .fv-card button.btn:not(.sec)")
        n = min(2, btns.count())
        for _ in range(n):
            pg.locator("#sug_box .fv-card button.btn:not(.sec)").first.click(); pg.wait_for_timeout(200)
        r["apos_cadastro"] = pg.evaluate(ESTADO)
        # nova busca (troca de aba) - a caixa deve manter
        pg.click("#fv_s_man")
        pg.fill("#m_nome", "[TESTE R33] Fornecedor Novo"); pg.fill("#m_email", "r33@teste.local")
        pg.fill("#m_desc", "curto"); pg.click("text=+ Adicionar à caixa")
        r["manual_desc_curta_recusada"] = len(pg.evaluate("() => FV.cart")) == r["apos_cadastro"]["caixa"].__len__()
        pg.fill("#m_desc", "revende notebooks e perifericos de informatica"); pg.click("text=+ Adicionar à caixa"); pg.wait_for_timeout(200)
        r["apos_manual"] = pg.evaluate(ESTADO)
        # remover 1 e re-adicionar pelo resultado
        if n:
            pg.locator(".fv-rm").first.click(); pg.wait_for_timeout(200)
        r["apos_remover"] = pg.evaluate(ESTADO)
        # rolar ate o fim: caixa deve continuar visivel (sticky)
        pg.evaluate("() => document.getElementById('ov_dossie').scrollTo(0, 99999)"); pg.wait_for_timeout(300)
        r["caixa_top_rolado"] = pg.evaluate("() => Math.round(document.getElementById('fv_box').getBoundingClientRect().top)")
        pg.evaluate("() => document.getElementById('ov_dossie').scrollTo(0, 0)"); pg.wait_for_timeout(200)
        pg.screenshot(path="shots/r33_caixa_%d.png" % W)
        pg.click("#fv_s_cad"); pg.wait_for_timeout(200)
        pg.set_viewport_size({"width": W, "height": 2400}); pg.wait_for_timeout(300)
        pg.screenshot(path="shots/r33_aba_%d.png" % W)
        pg.set_viewport_size({"width": W, "height": H}); pg.wait_for_timeout(200)
        # convidar (bloqueado no teste) -> itens ficam na caixa com erro
        pg.locator(".fv-bfoot button.btn.mini").click()
        pg.wait_for_function("() => FV.cart.length===0 || FV.cart.every(c=>c.erro)", timeout=60000); pg.wait_for_selector("#fv_box", timeout=90000); pg.wait_for_timeout(1500)
        r["apos_convite_bloqueado"] = pg.evaluate(ESTADO)
        pg.screenshot(path="shots/r33_erro_%d.png" % W)
        r["erros_js"] = erros
        res[W] = r
        pg.close()
    b.close()
res["acoes_reais_lidas"] = sorted(set(PASS)); res["acoes_bloqueadas"] = sorted(set(BLOQ))
print(json.dumps(res, ensure_ascii=False, indent=1))
