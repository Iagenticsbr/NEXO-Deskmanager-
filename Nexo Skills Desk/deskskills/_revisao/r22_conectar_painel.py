# -*- coding: utf-8 -*-
"""R22 (SO LEITURA): abre a pagina REAL que o Painel recebe do 8923 (data:base64 + sandbox do Painel),
conecta a ORIGEM com as chaves do .env (login + leitura) e registra todas as requisicoes/respostas. Nada e gravado."""
import os, sys, json, base64, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd, _dm_conn
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
d, f, _ = dd.pull("8923"); m = d["TMaestro"]
rq = urllib.request.Request(m["Token"], data=json.dumps({"prefixo": "iagentics", "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}).encode(), headers={"Content-Type": "application/json"})
x = json.loads(urllib.request.urlopen(rq, context=ssl.create_default_context(), timeout=60).read())
SRC = "data:%s;base64,%s" % (x["type"], x["base64"])
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 900})
    ev = []
    pg.on("request", lambda r: ev.append("REQ %s %s" % (r.method, r.url[:110])) if "lambda" in r.url else None)
    pg.on("response", lambda r: ev.append("RESP %d %s" % (r.status, r.url[:80])) if "lambda" in r.url else None)
    pg.on("requestfailed", lambda r: ev.append("FALHOU %s %s" % (r.url[:80], r.failure)))
    pg.on("pageerror", lambda e: ev.append("PAGEERROR " + str(e)[:200]))
    pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:880px'></iframe></body></html>" % SB)
    pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", SRC); pg.wait_for_timeout(2500)
    fr = pg.frames[1]
    print("API dentro do iframe:", fr.evaluate("()=>API.slice(0,70)+'...'+(API.indexOf('token=')>-1?' (com token)':' (SEM token)')"))
    fr.fill("#o_pref", _dm_conn.PREFIXO) if fr.query_selector("#o_pref") else None
    fr.fill("#o_op", _dm_conn._OPERADOR); fr.fill("#o_amb", _dm_conn._AMBIENTE); fr.click("#b_or")
    fr.wait_for_function("document.getElementById('s_or').textContent.indexOf('conectando')<0", timeout=120000)
    print("status origem:", fr.inner_text("#s_or"), "|", fr.inner_text("#m_or")[:200])
    pg.screenshot(path=os.path.join(AQUI, "shots", "r22_painel_conectar.png"))
    for e in ev: print("  ", e.replace(m["Token"].split("token=")[1], "<token>"))
    br.close()
