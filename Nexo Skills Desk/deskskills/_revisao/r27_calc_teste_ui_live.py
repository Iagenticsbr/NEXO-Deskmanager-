# -*- coding: utf-8 -*-
"""R27 (ao vivo): abre a Calculadora PUBLICADA como o Painel abre (POST do Painel -> data:base64 num iframe sandbox)
e exercita Tempo real, IA e Simulacao. Bloqueia salvar_config (nao grava precos). Uso: python r27_calc_teste_ui_live.py [iagentics]"""
import os, sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import requests
from r23_env import Amb
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
A = Amb(sys.argv[1] if len(sys.argv) > 1 else "iagentics"); A.login()
st = json.load(open(os.path.join(AQUI, "r20_inv", "calc_deploy.json"), encoding="utf-8"))[A.prefixo]
d, f = A.pull(st["chave"]); URL = d["TMaestro"]["Token"]
x = requests.post(URL, json={"prefixo": A.prefixo, "operador_cod": st["operadores"].split(",")[0], "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, timeout=90).json()
SRC = "data:%s;base64,%s" % (x["type"], x["base64"])
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
erros, acoes, bloqueadas, falhas = [], [], [], []
def ok(c, t):
    print(("  OK   " if c else "  FALHA ") + t)
    if not c:
        falhas.append(t)
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 900})
    pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
    pg.on("console", lambda m: erros.append(m.text[:200]) if m.type == "error" else None)
    def rota(route):
        b = json.loads(route.request.post_data or "{}") if route.request.method == "POST" else {}
        acoes.append(b.get("acao"))
        if b.get("acao") == "salvar_config":
            bloqueadas.append("salvar_config"); return route.fulfill(status=200, content_type="application/json", body='{"ok":"N","erro":"bloqueado no teste"}')
        return route.continue_()
    pg.route(URL.split("?")[0] + "**", rota)
    pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:3200px'></iframe></body></html>" % SB)
    pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", SRC); pg.wait_for_timeout(1000)
    fr = pg.frames[1]
    fr.wait_for_function("document.getElementById('s_tr').textContent.indexOf('Atualizado')>-1||document.getElementById('m_acesso').textContent", timeout=180000)
    ok(not fr.inner_text("#m_acesso").strip(), "abriu pelo Painel sem erro de acesso")
    print("   KPIs:", fr.inner_text("#tr_kpis").replace("\n", " | ")[:500])
    ok(fr.evaluate("()=>document.querySelectorAll('#tr_tb tr:not(.hide)').length") >= 10, "tabela por Maestro preenchida")
    fr.click("#b_ia"); fr.wait_for_function("!document.getElementById('b_ia').disabled", timeout=300000)
    ok("lise de" in fr.inner_text("#s_ia"), "analise de IA: " + fr.inner_text("#s_ia"))
    print("   KPIs com IA:", fr.inner_text("#tr_kpis").replace("\n", " | ")[-200:])
    pg.screenshot(path=os.path.join(AQUI, "shots", "r27_calc_live_tempo_real_1366.png"), full_page=True)
    fr.click("#mt_sim"); pg.wait_for_timeout(600)
    print("   jornada (100 RC/mes):", fr.inner_text("#j_kpis").replace("\n", " | ")[:400])
    ok("Execu" in fr.inner_text("#j_kpis"), "simulacao por jornada calcula")
    pg.screenshot(path=os.path.join(AQUI, "shots", "r27_calc_live_simulacao_1366.png"), full_page=True)
    br.close()
ok(not erros, "sem erros JS: %s" % erros)
ok(set(a for a in acoes if a) <= {"inicio", "tempo_real", "ia_resumo"}, "acoes chamadas: %s" % sorted(set(a for a in acoes if a)))
print("FALHAS:", len(falhas), falhas)
