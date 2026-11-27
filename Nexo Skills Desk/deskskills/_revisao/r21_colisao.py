# -*- coding: utf-8 -*-
"""R21 (SO LEITURA, local): carrega os bundles publicos do Painel (All.min.js, App.min.js) numa pagina em branco,
injeta a pagina do embed com jQuery .html() (como seria se o Painel nao usasse iframe) e lista:
 - nomes globais da pagina que colidem com globais do Painel
 - erros de pagina. Compara 8923 x 8704."""
import os, re, json, tempfile
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
T = tempfile.gettempdir()
bund = [open(os.path.join(T, n), encoding="utf-8").read() for n in ("dm_all.min.js", "dm_app.min.js")]
with sync_playwright() as p:
    br = p.chromium.launch()
    for k in ("8704", "8923"):
        html = open(os.path.join(AQUI, "r20_inv", "served_%s.html" % k), encoding="utf-8").read()
        scripts = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
        nomes = set()
        for s in scripts:
            nomes |= set(re.findall(r"(?m)(?:^|[;}\s])function\s+([A-Za-z_$][\w$]*)\s*\(", s))
            nomes |= set(re.findall(r"(?m)(?:^|[;}])\s*(?:var|let|const)\s+([A-Za-z_$][\w$]*)", s))
        pg = br.new_page()
        erros = []
        pg.on("pageerror", lambda ex, e=erros: e.append(str(ex)[:200]))
        pg.set_content("<html><body><div id=ContainerApp></div></body></html>")
        for b in bund:
            try: pg.add_script_tag(content=b)
            except Exception as ex: erros.append("bundle: " + str(ex)[:120])
        globais = set(pg.evaluate("()=>Object.keys(window)"))
        col = sorted(n for n in nomes if n in globais)
        n0 = len(erros)
        try:
            pg.evaluate("(h)=>{ window.jQuery ? jQuery('#ContainerApp').html(h) : (document.getElementById('ContainerApp').innerHTML=h) }", html)
        except Exception as ex:
            erros.append("inject: " + str(ex)[:200])
        pg.wait_for_timeout(1500)
        print("==", k, "globais da pagina:", len(nomes), "| colidem com o Painel:", col)
        print("   erros so da injecao:", erros[n0:][:8])
        pg.close()
    br.close()
