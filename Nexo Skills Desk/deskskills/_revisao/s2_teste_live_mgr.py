# -*- coding: utf-8 -*-
"""S2: Manager AO VIVO (como o Painel abre): aba Tickets com o backend real; abre o detalhe de um ticket e a config. SO LEITURA."""
import os, sys, json, base64, requests
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from playwright.sync_api import sync_playwright
from r28_env import amb
A = amb("iagentics"); d, f = A.pull("8923")
j = requests.post(d["TMaestro"]["Token"], json={"prefixo": "iagentics", "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, timeout=120).json()
html = base64.b64decode(j["base64"]).decode("utf-8")
F = []; ERR = []; ESC = []
def ok(c, t):
    print(("  OK    " if c else "  FALHA ") + t); F.append(t) if not c else None
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 900})
    pg.on("pageerror", lambda e: ERR.append(str(e)[:200]))
    pg.on("request", lambda r: ESC.append(json.loads(r.post_data or "{}").get("acao")) if r.method == "POST" and r.post_data and r.post_data.startswith("{") else None)
    SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads"
    pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:3000px'></iframe></body></html>" % SB)
    pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", "data:text/html;base64," + j["base64"]); pg.wait_for_timeout(2500)
    fr = pg.frames[1]
    fr.click("#mt_tkt"); fr.wait_for_function("/ticket\\(s\\)|Falha/.test(document.getElementById('k_s').textContent+document.getElementById('k_m').textContent)", timeout=90000)
    ok("ticket(s)" in fr.inner_text("#k_s"), "aba Tickets carregou do backend real: " + fr.inner_text("#k_s"))
    print("    KPIs:", fr.inner_text("#k_kpis").replace("\n", " "))
    fr.check("#k_fech"); n = fr.evaluate("document.querySelectorAll('.kcard').length"); ok(n >= 7, "%d tickets (com cancelados de teste) no pipeline" % n)
    pg.screenshot(path=os.path.join(AQUI, "shots", "s2_live_mgr_pipeline.png"))
    fr.click(".kcard >> nth=0"); fr.wait_for_selector("#k_det_t", timeout=90000)
    ok("Histórico do chamado" in fr.inner_text("#k_det"), "detalhe real com historico do Desk")
    pg.screenshot(path=os.path.join(AQUI, "shots", "s2_live_mgr_detalhe.png"), full_page=True)
    fr.click("text=Equipe e SLA"); fr.wait_for_selector("#k_cfg_t", timeout=60000)
    ok("iagentics" in fr.inner_text("#k_cfg") and "iagenticshmg" in fr.inner_text("#k_cfg"), "config real: corretores em iagentics e iagenticshmg")
    br.close()
ok(set(x for x in ESC if x and x.startswith("tk_")) <= {"tk_lista", "tk_ver", "tk_config"}, "so leituras: %s" % sorted(set(ESC)))
ok(not ERR, "sem erros JS: %s" % ERR)
print("\n%d falha(s)" % len(F)); sys.exit(1 if F else 0)
