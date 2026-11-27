# -*- coding: utf-8 -*-
"""R21 (SO LEITURA): abre a pagina publicada do 8923 dentro de iframes como o Painel faz
(sandbox sem allow-same-origin; via src e via srcdoc) e coleta erros de console / pageerror.
Nenhum botao e clicado."""
import os, sys, json, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
chave = sys.argv[1] if len(sys.argv) > 1 else "8923"
d, f, _ = dd.pull(chave)
GET = d["TMaestro"]["TokenGet"]
html = urllib.request.urlopen(GET, context=ssl.create_default_context(), timeout=90).read().decode("utf-8", "replace")
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
import base64
DATA = "data:text/html;base64," + base64.b64encode(html.encode("utf-8")).decode()
casos = {
    "direto": None,
    "iframe_data_base64": "<iframe id=f sandbox='%s' src='%s' style='width:1300px;height:850px'></iframe>" % (SB, DATA),
    "iframe_src_sandbox": "<iframe id=f sandbox='%s' src='%s' style='width:1300px;height:850px'></iframe>" % (SB, GET),
    "iframe_src_sem_sandbox": "<iframe id=f src='%s' style='width:1300px;height:850px'></iframe>" % GET,
    "iframe_srcdoc_sandbox": "<iframe id=f sandbox='%s' style='width:1300px;height:850px'></iframe>" % SB,
}
with sync_playwright() as p:
    br = p.chromium.launch()
    for nome, host in casos.items():
        pg = br.new_page(viewport={"width": 1366, "height": 900})
        erros = []
        pg.on("console", lambda m, e=erros: e.append("console." + m.type + ": " + m.text[:300]) if m.type in ("error", "warning") else None)
        pg.on("pageerror", lambda ex, e=erros: e.append("PAGEERROR: " + str(ex)[:300]))
        if host is None:
            pg.goto(GET, wait_until="networkidle")
            fr = pg.main_frame
        else:
            pg.set_content("<html><body style='margin:0'>" + host + "</body></html>")
            if "srcdoc" in nome:
                pg.eval_on_selector("#f", "(e,h)=>{e.srcdoc=h}", html)
            pg.wait_for_timeout(6000)
            fr = pg.frames[1] if len(pg.frames) > 1 else None
        estado = "sem frame"
        if fr:
            try:
                estado = fr.evaluate("()=>({titulo:document.title, h1:(document.querySelector('h1')||{}).textContent, botao_or:!!document.getElementById('b_or'), corpo:document.body?document.body.innerText.slice(0,160):''})")
                estado["fetch"] = fr.evaluate("async ()=>{try{var r=await fetch(API,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});return 'HTTP '+r.status}catch(e){return 'ERRO '+e.message}}") if fr.evaluate("()=>typeof API!=='undefined'") else "sem API"
                estado["storage"] = fr.evaluate("()=>{try{localStorage.setItem('x','1');return 'ok'}catch(e){return 'ERRO '+e.name}}")
            except Exception as ex:
                estado = "eval falhou: " + str(ex)[:200]
        pg.screenshot(path=os.path.join(AQUI, "shots", "r21_%s_%s.png" % (chave, nome)))
        print("==", nome, "|", json.dumps(estado, ensure_ascii=True)[:400])
        for e in erros:
            print("   ", e)
        pg.close()
    br.close()
