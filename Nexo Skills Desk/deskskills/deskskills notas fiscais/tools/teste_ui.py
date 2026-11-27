# -*- coding: utf-8 -*-
"""Teste de interface: abre a pagina como a aba do Space abre (POST so com operador_cod -> {type, base64}),
percorre as telas (MIA primeiro), conversa com a MIA, abre Configuracoes > Certificado e SEFAZ, tira prints
(1366 e 390) e falha se houver erro de JavaScript ou rolagem horizontal no celular.
Funciona com a base vazia ou com notas reais. Uso: python tools/teste_ui.py [operador]"""
import os, sys, base64, requests, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from local import Local
from dm import RAIZ
from playwright.sync_api import sync_playwright
OP = sys.argv[1] if len(sys.argv) > 1 else "4"
L = Local()
SH = os.path.join(RAIZ, "shots")
os.makedirs(SH, exist_ok=True)
for f in os.listdir(SH):
    os.remove(os.path.join(SH, f))
j = requests.post(L.urls["interface"], json={"operador_cod": OP}, timeout=90).json()
assert j.get("type") == "text/html", "Space nao recebeu {type, base64}: %r" % str(j)[:200]
html = base64.b64decode(j["base64"]).decode("utf-8")
assert 'TICKET="' + OP + "|" in html, "pagina sem ticket do operador"
src = "data:text/html;base64," + j["base64"]
erros, passos, falhas = [], [], []
with sync_playwright() as p:
    b = p.chromium.launch()
    for larg, alt in ((1366, 900), (390, 844)):
        pg = b.new_page(viewport={"width": larg, "height": alt})
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.on("console", lambda m: erros.append(m.text) if m.type == "error" and "fonts.g" not in m.text else None)
        pg.goto(src)

        def esperar(sel, t=90000):
            pg.wait_for_selector(sel, timeout=t)
            time.sleep(0.7)

        def shot(nome, cheia=False):
            pg.screenshot(path=os.path.join(SH, "%s_%d.png" % (nome, larg)), full_page=cheia)
            passos.append("%s_%d" % (nome, larg))
        esperar("#miaIns .icard, #miaIns .erro")
        esperar("#miaKp .k b:not(:empty)")
        if "carregando" in pg.inner_text("#miaKp"):
            time.sleep(3)
        shot("mia")
        menu_on = pg.eval_on_selector(".ni.on", "e=>e.textContent")
        if menu_on.strip() != "MIA":
            falhas.append("tela inicial nao e a MIA (%s)" % menu_on)
        chip = pg.query_selector("#miaChips .chipx")
        if chip:
            chip.click()
            esperar("#miaChat .msg:not(.u) .fonte, #miaChat .msg:last-child .bub p")
            pg.wait_for_function("!document.getElementById('miaDig')", timeout=90000)
            time.sleep(0.5)
        pg.fill("#miaIn", "Como ligo a busca automática da SEFAZ?")
        pg.press("#miaIn", "Enter")
        pg.wait_for_function("document.querySelectorAll('#miaChat .msg').length>=4 && !document.getElementById('miaDig')", timeout=90000)
        time.sleep(0.5)
        shot("mia_conversa")
        if larg == 390:
            larg_doc = pg.evaluate("document.documentElement.scrollWidth")
            if larg_doc > 392:
                falhas.append("rolagem horizontal no celular: %dpx" % larg_doc)
            pg.click("#btMenu"); time.sleep(0.5); shot("menu_aberto")
            pg.click(".side >> text=Banco de notas"); esperar("#app .card"); shot("notas")
            break
        pg.click(".side >> text=Visão geral"); esperar("#app .manchete, #app .vazio, #app .grade3 .kpi"); shot("visao", True)
        pg.click(".side >> text=Recomendações"); esperar("#app .rec, #app .vazio"); shot("recs")
        pg.click(".side >> text=Banco de notas"); esperar("#app tr.cl, #app .vazio"); shot("notas")
        if pg.query_selector("#app tr.cl"):
            pg.eval_on_selector("#app tr.cl", "e=>e.click()"); esperar(".drawer.aberto h2"); shot("nota_detalhe"); pg.keyboard.press("Escape")
        pg.click(".side >> text=Fornecedores"); esperar("#app tr.cl, #app .vazio"); shot("fornecedores")
        pg.click(".side >> text=Revisão"); esperar("#app table.resp, #app .vazio"); shot("revisao")
        pg.click(".side >> text=Configurações"); esperar(".abas"); shot("config_empresas")
        pg.click(".abas >> text=Certificado e SEFAZ"); esperar("#cf_pfx"); shot("config_certificado", True)
        for aba in ("Entradas de nota", "Preferências", "Usuários e perfis", "Dados"):
            pg.click(".abas >> text=" + aba); time.sleep(4); shot("config_" + aba.split()[0].lower())
        pg.click("#btEnviar"); esperar(".modal.aberto .solta"); shot("envio")
        pg.keyboard.press("Escape")
        pg.click("button[aria-label=Avisos]"); time.sleep(0.5); shot("avisos")
        pg.click(".brandx"); esperar("#miaIns"); shot("mia_volta")
    b.close()
print("telas:", len(passos), passos)
print("erros JS:", erros or "nenhum")
print("falhas:", falhas or "nenhuma")
sys.exit(1 if erros or falhas else 0)
