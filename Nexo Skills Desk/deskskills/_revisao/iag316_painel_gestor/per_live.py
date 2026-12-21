# -*- coding: utf-8 -*-
"""Tela REAL do hmg (so leitura): escolhe 01/11 a 07/11 no periodo personalizado e tira print."""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.argv = ["shots.py"]
src = open(os.path.join(AQUI, "shots.py"), encoding="utf-8").read().split("os.makedirs(SAIDA")[0]
g = {"__file__": os.path.join(AQUI, "shots.py")}
exec(src, g)
from playwright.sync_api import sync_playwright
OUT = os.path.join(AQUI, "prints", "depois")
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 1366, "height": 768})
    pg.add_init_script(g["INIT"])
    pg.goto(g["URL"], timeout=90000)
    pg.wait_for_function("document.querySelectorAll('#kp .k2').length===8", timeout=120000)
    pg.click("#per_btn")
    pg.fill("#p_de", "2026-11-01")
    pg.fill("#p_ate", "2026-11-07")
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(OUT, "periodo_aberto_hmg.png"))
    pg.click(".perbt .pri")
    pg.wait_for_function("document.getElementById('gper').textContent.indexOf('escolhido')>-1", timeout=120000)
    pg.wait_for_timeout(1500)
    pg.screenshot(path=os.path.join(OUT, "periodo_aplicado_hmg.png"))
    print("gper:", pg.inner_text("#gper"), "| rotulo:", pg.inner_text("#per_lbl"))
    print("RCs no funil:", pg.evaluate("[...document.querySelectorAll('#funilvg .fstep')].map(e=>e.innerText.replace(/\\n/g,' '))"))
    pg.click('[role=tab][data-tab="hrc"]')
    pg.wait_for_timeout(9000)
    print("historico RCs:", pg.inner_text("#hc_kp")[:200].replace("\n", " "))
    b.close()
