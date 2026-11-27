# -*- coding: utf-8 -*-
"""R25 (ao vivo, SO LEITURA): abas 'Uso e relatorio CS' e 'Bugs e riscos' do Nexo Manager publicado (como o Painel abre)."""
import os, sys, json, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
st = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json")))
d, f, _ = dd.pull(st["chave"]); URL = d["TMaestro"]["Token"]
rq = urllib.request.Request(URL, data=json.dumps({"prefixo": "iagentics", "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}).encode(), headers={"Content-Type": "application/json"})
x = json.loads(urllib.request.urlopen(rq, context=ssl.create_default_context(), timeout=60).read())
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
erros, escritas = [], []
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
    pg.on("console", lambda m: erros.append(m.text[:200]) if m.type == "error" else None)
    def rota(route):
        b = json.loads(route.request.post_data or "{}") if route.request.method == "POST" else {}
        if b.get("acao") in ("criar_table", "criar_maestro", "publicar", "criar_cron", "criar_embed", "mgr_salvar_ambiente"):
            escritas.append(b.get("acao")); return route.fulfill(status=200, content_type="application/json", body='{"ok":"N","erro":"bloqueado no teste"}')
        return route.continue_()
    pg.route(URL.split("?")[0] + "**", rota)
    pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:2600px'></iframe></body></html>" % SB)
    pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", "data:%s;base64,%s" % (x["type"], x["base64"])); pg.wait_for_timeout(1500)
    fr = pg.frames[1]
    fr.wait_for_function("document.getElementById('s_amb').textContent.indexOf('Atualizado')>-1", timeout=200000)
    fr.evaluate("mtab('uso')")
    for alvo in ("iagentics", "*"):
        fr.select_option("#u_amb", alvo); fr.select_option("#u_dias", "30"); fr.click("#b_uso")
        fr.wait_for_function("document.getElementById('s_uso').textContent.indexOf('Gerado')>-1", timeout=300000)
        print("== uso", alvo, ":", fr.inner_text("#u_out")[:900].replace("\n", " | "))
        print("   celulas do mapa de calor:", fr.evaluate("()=>document.querySelectorAll('#u_out td.c').length"))
        pg.screenshot(path=os.path.join(AQUI, "shots", "r25_uso_%s_1366.png" % ("todos" if alvo == "*" else alvo)), full_page=False)
        with pg.expect_download() as dl:
            fr.click("text=Exportar CSV")
        print("   CSV:", dl.value.suggested_filename)
    fr.evaluate("mtab('bug')"); fr.click("#b_bug")
    fr.wait_for_function("document.getElementById('s_bug').textContent.indexOf('conclu')>-1", timeout=900000)
    print("== bugs:", fr.inner_text("#b_kpis").replace("\n", " | "))
    print(fr.inner_text("#b_out")[:2500])
    pg.screenshot(path=os.path.join(AQUI, "shots", "r25_bugs_1366.png"), full_page=False)
    br.close()
print("\nescritas disparadas:", escritas, "| erros JS:", erros)
