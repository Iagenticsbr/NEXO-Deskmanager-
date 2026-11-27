# -*- coding: utf-8 -*-
"""R27: teste de UI LOCAL da Calculadora: pagina real (como o deploy monta, aberta via data: num iframe sandbox igual ao Painel)
+ backend real executado num servidor local contra o ambiente real, SO LEITURA (TID=0: nenhuma gravacao possivel).
Uso: python r27_calc_teste_ui_local.py [iagentics|hmg]"""
import os, sys, json, time, hmac, hashlib, base64, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
import r27_calc_deploy as cd
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
AMB = sys.argv[1] if len(sys.argv) > 1 else "iagentics"
A = Amb(AMB); A.login()
SEG = "u" * 64; PORT = 8767
b2, tpl, p2, n = cd.montar(A.prefixo, "0", "http://127.0.0.1:%d/" % PORT, SEG, "4", 0)
COMP = compile(b2, "calc", "exec")
chamadas = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "Content-Type"); self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        chamadas.append(body.get("acao"))
        g = {"memoria": {"BEGIN_init": body, "PARSE_Authorization": {"Authorization": A.tok}}}
        exec(COMP, g)
        out = json.dumps({"resultado": g["resultado"]}).encode()
        self.send_response(200); self._cors(); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(out)
srv = ThreadingHTTPServer(("127.0.0.1", PORT), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
m = "4|%d" % (int(time.time()) + 3600); TK = m + "|" + hmac.new(SEG.encode(), m.encode(), hashlib.sha256).hexdigest()
html = tpl.replace('var TICKET="__TICKET__"', 'var TICKET="%s"' % TK)
SRC = "data:text/html;base64," + base64.b64encode(html.encode("utf-8")).decode()
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
erros = []; falhas = []
def ok(c, t):
    print(("  OK   " if c else "  FALHA ") + t)
    if not c:
        falhas.append(t)
with sync_playwright() as p:
    br = p.chromium.launch()
    for vw in ((1366, 900), (390, 800)):
        pg = br.new_page(viewport={"width": vw[0], "height": vw[1]})
        pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
        pg.on("console", lambda x: erros.append(x.text[:200]) if x.type == "error" else None)
        pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:3000px'></iframe></body></html>" % SB)
        pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", SRC); pg.wait_for_timeout(800)
        fr = pg.frames[1]
        fr.wait_for_function("document.getElementById('s_tr').textContent.indexOf('Atualizado')>-1||document.getElementById('m_acesso').textContent", timeout=120000)
        ok(not fr.inner_text("#m_acesso").strip(), "abriu sem erro de acesso (%dx%d)" % vw)
        k = fr.inner_text("#tr_kpis").replace("\n", " | ")
        print("   KPIs:", k[:400])
        ok("Contratado" in k and "Consumo" in k, "KPIs de contratado/consumo")
        linhas = fr.evaluate("()=>document.querySelectorAll('#tr_tb tr:not(.hide)').length")
        ok(linhas >= 5, "tabela por Maestro com %d linhas" % linhas)
        if vw[0] == 1366:
            pg.screenshot(path=os.path.join(AQUI, "shots", "r27_calc_tempo_real_1366.png"), full_page=True)
            fr.select_option("#f_grp", "Nexo"); pg.wait_for_timeout(300)
            ln = fr.evaluate("()=>document.querySelectorAll('#tr_tb tr:not(.hide)').length"); ok(0 < ln <= linhas, "filtro so Nexo: %d linhas" % ln)
            fr.select_option("#f_grp", "")
            # IA
            fr.click("#b_ia")
            fr.wait_for_function("!document.getElementById('b_ia').disabled", timeout=300000)
            s = fr.inner_text("#s_ia"); print("   IA:", s); ok("An" in s and "lise de" in s, "analise de IA concluida")
            ok(fr.evaluate("()=>document.querySelectorAll('#ia_out tbody tr').length") >= 3, "tabela de IA com Maestros")
            ok("IA" in fr.inner_text("#tr_kpis"), "KPI de IA preenchido: " + fr.inner_text("#tr_kpis").replace("\n", " | ")[-160:])
            b = fr.query_selector("#tr_tb button")
            if b:
                b.click(); pg.wait_for_timeout(300); ok("Onde a IA" in fr.inner_text("#tr_tb"), "detalhe de IA por acao abre")
            pg.screenshot(path=os.path.join(AQUI, "shots", "r27_calc_ia_1366.png"), full_page=True)
            # Simulacao por jornada
            fr.click("#mt_sim"); pg.wait_for_timeout(500)
            jk = fr.inner_text("#j_kpis").replace("\n", " | "); print("   jornada:", jk[:300])
            ok("Execu" in jk and fr.evaluate("()=>document.querySelectorAll('#j_tb tr').length") >= 10, "jornada Nexo montada")
            ok("não existe" not in fr.inner_text("#j_tb") if AMB == "iagentics" else True, "todas as etapas acham o Maestro no ambiente")
            antes = fr.inner_text("#j_tf"); fr.fill("#j_rc", "1000"); pg.wait_for_timeout(200); depois = fr.inner_text("#j_tf")
            ok(antes != depois, "mudar RCs/mes recalcula (%s -> %s)" % (antes.replace("\t", " ")[:60], depois.replace("\t", " ")[:60]))
            pg.screenshot(path=os.path.join(AQUI, "shots", "r27_calc_sim_jornada_1366.png"), full_page=True)
            fr.click("#st_m"); pg.wait_for_timeout(300)
            mt = fr.inner_text("#m_tf"); ok(fr.evaluate("()=>document.querySelectorAll('#m_tb tr').length") >= 5, "simulacao por Maestro: " + mt.replace("\t", " ")[:80])
            fr.fill("#m_cres", "100"); pg.wait_for_timeout(200); ok(fr.inner_text("#m_tf") != mt, "crescimento recalcula")
            pg.screenshot(path=os.path.join(AQUI, "shots", "r27_calc_sim_maestro_1366.png"), full_page=True)
            # Precos: com TID=0 o salvar tem de mostrar erro claro (nada gravado)
            fr.click("#mt_pre"); fr.fill("#p_exec", "0.05"); fr.fill("#p_ia", "0.12"); fr.click("#b_pre")
            fr.wait_for_function("document.getElementById('m_pre').textContent", timeout=60000)
            ok("Table da calculadora nao configurada" in fr.inner_text("#m_pre"), "salvar precos sem Table = erro claro: " + fr.inner_text("#m_pre"))
            # custo com precos digitados localmente (sem salvar): simula aplicar CFG
            fr.evaluate("()=>{CFG.preco_execucao=0.05;CFG.preco_ia=0.12;CFG.valor_plano=0;renderTR();calcJ();calcM()}")
            ok("R$" in fr.inner_text("#tr_kpis"), "custo aparece com precos: " + fr.inner_text("#tr_kpis").replace("\n", " | ")[-120:])
            pg.screenshot(path=os.path.join(AQUI, "shots", "r27_calc_precos_1366.png"), full_page=True)
        else:
            pg.screenshot(path=os.path.join(AQUI, "shots", "r27_calc_390.png"), full_page=False)
            sw = fr.evaluate("()=>document.documentElement.scrollWidth"); ok(sw <= 400, "sem rolagem horizontal no celular (scrollWidth=%d)" % sw)
        pg.close()
    br.close()
srv.shutdown()
print("acoes chamadas:", sorted(set(c for c in chamadas if c)))
ok(not [c for c in chamadas if c not in ("inicio", "tempo_real", "ia_resumo", "salvar_config", "amostra", "analisar")], "so acoes conhecidas")
ok(not erros, "sem erros JS: %s" % erros)
print("FALHAS:", len(falhas), falhas)
