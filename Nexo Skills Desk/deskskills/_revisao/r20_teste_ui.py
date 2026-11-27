# -*- coding: utf-8 -*-
"""R20: teste de interface do migrador publicado (Playwright). Origem real (somente leitura); o 'conectar destino'
e interceptado e respondido com um destino ficticio vazio, para exercitar inventario/analise/simulacao SEM gravar nada.
O botao Migrar NAO e clicado."""
import os, sys, json
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import _dm_conn, dm_deploy as dd
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
st = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json")))
d, f, _ = dd.pull(st["chave"])
GET = d["TMaestro"]["TokenGet"]; URL = d["TMaestro"]["Token"]
SHOTS = os.path.join(AQUI, "shots")
erros_console, escritas = [], []
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={"width": 1366, "height": 900})
    pg.on("console", lambda m: erros_console.append(m.text) if m.type == "error" else None)
    def rota(route):
        req = route.request
        if req.method == "POST":
            try:
                body = json.loads(req.post_data or "{}")
            except Exception:
                body = {}
            if body.get("acao") in ("criar_table", "criar_maestro", "publicar", "criar_cron", "criar_embed"):
                escritas.append(body.get("acao")); return route.fulfill(status=200, content_type="application/json", body='{"ok":"N","erro":"bloqueado no teste"}')
            if body.get("acao") == "conectar" and body.get("lado") == "destino":
                return route.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": "S", "token": "tok-ficticio", "prefixo": "destino-teste", "prefixo_confirmado": "", "maestros": 0, "tables": 0, "existentes": {"maestros": [], "tables": [], "embeds": [], "crons": []}}))
        return route.continue_()
    pg.route(URL.split("?")[0] + "**", rota)
    pg.goto(GET, wait_until="networkidle")
    pg.screenshot(path=os.path.join(SHOTS, "r20_migrador_inicio_1366.png"), full_page=True)
    pg.fill("#o_op", _dm_conn._OPERADOR); pg.fill("#o_amb", _dm_conn._AMBIENTE)
    pg.click("#b_or"); pg.wait_for_function("document.getElementById('s_or').textContent.indexOf('conectado:')>-1 || document.getElementById('s_or').textContent==='erro'", timeout=90000)
    print("origem:", pg.inner_text("#s_or"), "|", pg.inner_text("#m_or"))
    pg.fill("#d_pref", "destino-teste"); pg.fill("#d_op", "x"); pg.fill("#d_amb", "y"); pg.click("#b_de")
    pg.wait_for_function("document.getElementById('inv_res').textContent.indexOf('Marque o que vai')>-1", timeout=240000)
    print("inventario:", pg.inner_text("#inv_res"))
    print("numeracao:", pg.inner_text("#numinfo")[:220])
    n_t = pg.eval_on_selector_all("#v_t input[type=checkbox]", "e=>e.filter(x=>x.checked).length")
    n_m = pg.eval_on_selector_all("#v_m input[type=checkbox]", "e=>e.filter(x=>x.checked).length")
    n_c = pg.eval_on_selector_all("#v_c input[type=checkbox]", "e=>e.filter(x=>x.checked).length")
    print("selecionados por padrao: maestros=%d tables=%d crons=%d" % (n_m, n_t, n_c))
    pg.screenshot(path=os.path.join(SHOTS, "r20_migrador_inventario_1366.png"), full_page=True)
    pg.click("#tb_t"); pg.screenshot(path=os.path.join(SHOTS, "r20_migrador_tables_1366.png"), full_page=True)
    pg.click("#tb_k"); pg.screenshot(path=os.path.join(SHOTS, "r20_migrador_constantes_1366.png"), full_page=True)
    pg.click("#b_sim"); pg.wait_for_function("document.getElementById('m_sim').textContent.length>0", timeout=240000)
    print("simulacao:", pg.inner_text("#m_sim")[:600])
    print("botao migrar habilitado:", pg.is_enabled("#b_mig"))
    pg.screenshot(path=os.path.join(SHOTS, "r20_migrador_simulacao_1366.png"), full_page=True)
    pg.set_viewport_size({"width": 390, "height": 800}); pg.screenshot(path=os.path.join(SHOTS, "r20_migrador_390.png"), full_page=False)
    br.close()
print("chamadas de escrita disparadas pela UI:", escritas)
print("erros de console:", erros_console)
