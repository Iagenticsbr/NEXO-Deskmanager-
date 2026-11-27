# -*- coding: utf-8 -*-
"""R22 (ao vivo, SO LEITURA): abre o Migrador PUBLICADO exatamente como o Painel abre (POST com o contexto do operador ->
{type, base64} -> <iframe sandbox src="data:...">). Origem = ambiente atual (automatica). O 'conectar destino' e respondido
com um destino ficticio vazio; toda acao de escrita e bloqueada pelo teste. Roda inventario + simulacao. Migrar NAO e clicado."""
import os, sys, json, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd, _dm_conn
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
st = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json")))
d, f, _ = dd.pull(st["chave"]); URL = d["TMaestro"]["Token"]
rq = urllib.request.Request(URL, data=json.dumps({"prefixo": _dm_conn.PREFIXO, "operador_cod": st["operadores"].split(",")[0], "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}).encode(), headers={"Content-Type": "application/json"})
x = json.loads(urllib.request.urlopen(rq, context=ssl.create_default_context(), timeout=60).read())
SRC = "data:%s;base64,%s" % (x["type"], x["base64"])
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
erros, escritas = [], []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 900})
    pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
    pg.on("console", lambda m: erros.append(m.text[:200]) if m.type == "error" else None)
    def rota(route):
        req = route.request
        if req.method == "POST":
            body = json.loads(req.post_data or "{}")
            if body.get("acao") in ("criar_table", "criar_maestro", "publicar", "criar_cron", "criar_embed"):
                escritas.append(body.get("acao")); return route.fulfill(status=200, content_type="application/json", body='{"ok":"N","erro":"bloqueado no teste"}')
            if body.get("acao") == "conectar":
                return route.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": "S", "token": "tok-ficticio", "prefixo": "destino-teste", "prefixo_confirmado": "", "maestros": 0, "tables": 0, "existentes": {"maestros": [], "tables": [], "embeds": [], "crons": []}}))
        return route.continue_()
    pg.route(URL.split("?")[0] + "**", rota)
    pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:880px'></iframe></body></html>" % SB)
    pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", SRC); pg.wait_for_timeout(1500)
    fr = pg.frames[1]
    fr.wait_for_function("document.getElementById('s_or').textContent!=='verificando...'", timeout=120000)
    print("origem:", fr.inner_text("#s_or"), "|", fr.inner_text("#m_or"))
    pg.screenshot(path=os.path.join(AQUI, "shots", "r22_painel_inicio_1366.png"))
    fr.fill("#d_pref", "destino-teste"); fr.fill("#d_op", "x"); fr.fill("#d_amb", "y"); fr.click("#b_de")
    fr.wait_for_function("document.getElementById('inv_res').textContent.indexOf('Marque o que vai')>-1", timeout=300000)
    print("inventario:", fr.inner_text("#inv_res"))
    sel = fr.evaluate("()=>({m:INV.maestros.filter(x=>x.sel).length+'/'+INV.maestros.length,t:INV.tables.filter(x=>x.sel).length+'/'+INV.tables.length,e:INV.embeds.filter(x=>x.sel).length+'/'+INV.embeds.length,c:INV.crons.filter(x=>x.sel).length+'/'+INV.crons.length,emb:INV.embeds.map(x=>x.titulo+' ['+x.menu+']'),migrador:INV.maestros.some(x=>/Migrador/.test(x.nome))})")
    print("selecionados por padrao:", json.dumps(sel, ensure_ascii=False))
    fr.click("#b_sim"); fr.wait_for_function("document.getElementById('m_sim').textContent.length>0", timeout=300000)
    print("simulacao:", fr.inner_text("#m_sim")[:300], "| Migrar habilitado:", fr.is_enabled("#b_mig"))
    pg.screenshot(path=os.path.join(AQUI, "shots", "r22_painel_simulacao_1366.png"), full_page=True)
    br.close()
print("escritas disparadas:", escritas, "| erros de console:", erros)
