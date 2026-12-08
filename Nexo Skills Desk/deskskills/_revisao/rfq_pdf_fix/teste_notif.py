# -*- coding: utf-8 -*-
"""IAG-313: confere, só leitura (proxy do teste_pdf bloqueia NotificarResultado), que o botão aparece no cartão
da OC e que o clique chama NotificarResultado com a RFQ certa. Sem envio de e-mail. uso: teste_notif.py <html> <rfq>"""
import os, sys, json
AQUI = os.path.dirname(os.path.abspath(__file__))
HTMLF, RFQ = sys.argv[1], sys.argv[2]
OUT = os.path.join(AQUI, "teste_notif")
os.makedirs(OUT, exist_ok=True)
sys.argv = [sys.argv[0], HTMLF, OUT]
src = open(os.path.join(AQUI, "teste_pdf.py"), encoding="utf-8").read().split("with sync_playwright() as p:")[0]
g = {"__file__": os.path.join(AQUI, "teste_pdf.py"), "__name__": "x"}
exec(src, g)
from playwright.sync_api import sync_playwright
pedidos = []
_px = g["proxy"]
def proxy(route, req):
    try:
        b = json.loads(req.post_data or "{}")
        pedidos.append((b.get("acao"), b.get("chaveRFQ")))
    except Exception:
        pass
    return _px(route, req)
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", headless=True)
    try:
        pg = br.new_page(viewport={"width": 1366, "height": 900})
        pg.set_default_timeout(20000)
        pg.on("pageerror", lambda e: g["log"].append("[pageerror] %s" % str(e)[:250]))
        pg.add_init_script(g["INIT"])
        pg.route("**/*.lambda-url.*/**", proxy)
        pg.route("https://rfq.local/", lambda r, q: r.fulfill(status=200, body=g["html"], headers={"content-type": "text/html; charset=utf-8"}))
        pg.goto("https://rfq.local/")
        pg.wait_for_timeout(9000)
        pg.evaluate("r=>abrirDossie(r)", RFQ)
        pg.wait_for_function("typeof DOS!=='undefined'&&DOS&&DOS.rfq&&DOS.rfq.rfq===%s" % json.dumps(RFQ), timeout=60000)
        pg.wait_for_timeout(2500)
        pg.evaluate("()=>{try{tab('oc')}catch(e){}}")
        pg.wait_for_timeout(2500)
        tem = pg.evaluate("()=>!!document.getElementById('nx_notif_oc')")
        print("botao no cartao da OC:", tem)
        if tem:
            pg.evaluate("()=>document.getElementById('nx_notif_oc').scrollIntoView({block:'center'})")
            pg.wait_for_timeout(800)
            pg.screenshot(path=os.path.join(OUT, "botao_notificar.png"))
            n0 = len(pedidos)
            pg.evaluate("()=>document.querySelector('#nx_notif_oc button').click()")
            pg.wait_for_timeout(3000)
            print("pedidos depois do clique:", pedidos[n0:])
            print("resposta na tela:", pg.inner_text("#nx_notif_res")[:150])
    finally:
        br.close()
print("\n".join(x for x in g["log"] if "pageerror" in x) or "sem erro de JS")
