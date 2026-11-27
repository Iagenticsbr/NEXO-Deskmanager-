# -*- coding: utf-8 -*-
"""R24 (ao vivo, SO LEITURA): abre o Nexo Manager publicado como o Painel abre e exercita Ambientes + Testes (fluxograma)."""
import os, sys, json, re, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd, _dm_conn
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
st = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json")))
d, f, _ = dd.pull(st["chave"]); URL = d["TMaestro"]["Token"]
rq = urllib.request.Request(URL, data=json.dumps({"prefixo": "iagentics", "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}).encode(), headers={"Content-Type": "application/json"})
x = json.loads(urllib.request.urlopen(rq, context=ssl.create_default_context(), timeout=60).read())
SRC = "data:%s;base64,%s" % (x["type"], x["base64"])
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
erros, escritas = [], []
alvos = sys.argv[1:] or ["iagenticshmg", "iagentics"]
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 900})
    pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
    pg.on("console", lambda m: erros.append(m.text[:200]) if m.type == "error" else None)
    def rota(route):
        b = json.loads(route.request.post_data or "{}") if route.request.method == "POST" else {}
        if b.get("acao") in ("criar_table", "criar_maestro", "publicar", "criar_cron", "criar_embed", "mgr_salvar_ambiente"):
            escritas.append(b.get("acao")); return route.fulfill(status=200, content_type="application/json", body='{"ok":"N","erro":"bloqueado no teste"}')
        return route.continue_()
    pg.route(URL.split("?")[0] + "**", rota)
    pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:2400px'></iframe></body></html>" % SB)
    pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", SRC); pg.wait_for_timeout(1500)
    fr = pg.frames[1]
    fr.wait_for_function("document.getElementById('s_amb').textContent.indexOf('Atualizado')>-1", timeout=200000)
    print("ambientes:", fr.inner_text("#amb_kpis").replace("\n", " | "))
    print(fr.inner_text("#amb_tb")[:500])
    pg.screenshot(path=os.path.join(AQUI, "shots", "r24_manager_ambientes_1366.png"))
    for alvo in alvos:
        fr.evaluate("(p)=>irTestar(p)", alvo)
        fr.wait_for_function("document.getElementById('s_tst').textContent.indexOf('Teste conclu')>-1||document.getElementById('t_graf').textContent.indexOf('Falha ao ler')>-1", timeout=600000)
        print("\n==", alvo, "|", fr.inner_text("#s_tst"))
        print("kpis:", fr.inner_text("#t_kpis").replace("\n", " | "))
        print("nos no fluxograma:", fr.evaluate("()=>document.querySelectorAll('#t_graf .nd').length"), "| arestas:", fr.evaluate("()=>document.querySelectorAll('#t_graf path[marker-end]').length"))
        print("onde quebrou:", fr.inner_text("#t_fal")[:600])
        fr.evaluate("()=>{var n=document.querySelector('#t_graf .nd');n&&n.dispatchEvent(new MouseEvent('click',{bubbles:true}))}")
        pg.wait_for_timeout(500)
        print("detalhe 1o no:", fr.inner_text("#t_det")[:300].replace("\n", " | "))
        pg.screenshot(path=os.path.join(AQUI, "shots", "r24_manager_teste_%s_1366.png" % alvo), full_page=True)
    br.close()
print("\nescritas disparadas:", escritas, "| erros JS:", erros)
