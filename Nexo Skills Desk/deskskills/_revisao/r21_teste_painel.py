# -*- coding: utf-8 -*-
"""R21 (LOCAL, sem gravar): emula o Painel. Pega o {type, base64} que o bloco PARSE_Page_Embed vai devolver
e abre como o Painel abre: <iframe sandbox=... src="data:"+type+";base64,"+base64>. Confere render, acentos e erros.
Tambem mostra o que acontece com HTML cru (formato antigo)."""
import os, sys, json, re
AQUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(AQUI, "r20_deploy_migrador.py"), encoding="utf-8").read().split("if not APPLY:")[0]
g = {"__file__": os.path.join(AQUI, "r20_deploy_migrador.py"), "__name__": "x"}
exec(compile(src, "deploy", "exec"), g)
emb = g["bloco_embed"](g["p2"])
ns = {"memoria": {"BEGIN_init": {"operador_cod": "4"}}}
exec(emb.split("\n", 1)[1], ns)
x = ns["response"]
from playwright.sync_api import sync_playwright
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
def painel(resp):
    # mesma expressao do Painel: x.url ? x.url : "data:"+x.type+";base64,"+x.base64
    try: x = json.loads(resp)
    except Exception: x = {}
    return x.get("url") or "data:%s;base64,%s" % (x.get("type", "undefined"), x.get("base64", "undefined"))
with sync_playwright() as p:
    br = p.chromium.launch()
    for nome, resp in (("novo {type,base64}", json.dumps(x)), ("antigo HTML cru", g["p2"])):
        pg = br.new_page(viewport={"width": 1366, "height": 900}); erros = []
        pg.on("pageerror", lambda ex, e=erros: e.append(str(ex)[:200]))
        pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:860px'></iframe></body></html>" % SB)
        pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", painel(resp))
        pg.wait_for_timeout(3000)
        fr = pg.frames[1] if len(pg.frames) > 1 else None
        try:
            info = fr.evaluate("()=>({h1:(document.querySelector('h1')||{}).textContent||'', botoes:document.querySelectorAll('button').length, acento:document.body.innerText.indexOf('somente leitura')>-1 && document.body.innerText.indexOf('\\u00e9')>-1})") if fr else "sem frame"
        except Exception as ex:
            info = "vazio (%s)" % str(ex)[:80]
        pg.screenshot(path=os.path.join(AQUI, "shots", "r21_painel_%s.png" % ("novo" if "novo" in nome else "antigo")))
        print("==", nome, "|", info, "| erros:", erros)
        pg.close()
    br.close()
