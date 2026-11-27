# -*- coding: utf-8 -*-
"""R26 (ao vivo, SO LEITURA): abre o Nexo Manager publicado como o Painel abre, aba Migrar ambiente,
le a mensagem da origem e chama o inventario REAL do backend (acao 'inventario', so leitura)."""
import os, sys, json, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = open(os.path.join(AQUI, "r26_ui_out.txt"), "w", encoding="utf-8")
def p(*a):
    s = " ".join(str(x) for x in a); OUT.write(s + "\n"); OUT.flush(); print(s.encode("ascii", "replace").decode())
st = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json")))
d, f, _ = dd.pull(st["chave"]); URL = d["TMaestro"]["Token"]
rq = urllib.request.Request(URL, data=json.dumps({"prefixo": "iagentics", "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}).encode(), headers={"Content-Type": "application/json"})
x = json.loads(urllib.request.urlopen(rq, context=ssl.create_default_context(), timeout=60).read())
SRC = "data:%s;base64,%s" % (x["type"], x["base64"])
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
LEITURA = {"inventario", "conectar", "analisar", "mgr_agente", "mgr_ambientes", "origem", None}
escritas, erros = [], []
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 900})
    pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
    def rota(route):
        b = json.loads(route.request.post_data or "{}") if route.request.method == "POST" else {}
        a = b.get("acao")
        if a and (a.startswith("criar") or a in ("publicar", "mgr_salvar_ambiente", "atualizar", "gravar")):
            escritas.append(a); return route.fulfill(status=200, content_type="application/json", body='{"ok":"N","erro":"bloqueado no teste"}')
        return route.continue_()
    pg.route(URL.split("?")[0] + "**", rota)
    pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:2400px'></iframe></body></html>" % SB)
    pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", SRC); pg.wait_for_timeout(1500)
    fr = pg.frames[1]
    fr.wait_for_function("document.getElementById('m_or') && document.getElementById('m_or').textContent.length>0", timeout=200000)
    p("TELA (passo 1, origem):", fr.inner_text("#m_or"))
    inv = fr.evaluate("async()=>{var r=await api({acao:'inventario'});return r}")
    if inv.get("ok") != "S":
        p("inventario falhou:", inv)
    else:
        p("INVENTARIO (o que o Migrador oferece para migrar): %d Maestros" % len(inv["maestros"]))
        for m in inv["maestros"]:
            p("  ", m["chave"], "|", m["nome"])
        p("Tables:", len(inv["tables"]), "| Embeds:", len(inv["embeds"]), "| Crons:", len(inv["crons"]))
    br.close()
p("escritas disparadas:", escritas, "| erros JS:", erros)
