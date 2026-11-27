# -*- coding: utf-8 -*-
"""R28: teste de UI LOCAL (Chromium) do popup na casca real montada como no deploy e da aba Satisfacao do Manager.
Backend = bloco real do 8784 e agente real rodando contra a Desk falsa (r28_fake). Nada vai para a Desk.
Uso: python r28_teste_ui.py [iagentics|hmg]"""
import os, sys, json, base64, re
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from playwright.sync_api import sync_playwright
import r28_deploy as R
from r28_fake import Desk, CC, Agente, ctx, perfil_row
AMB = sys.argv[1] if len(sys.argv) > 1 else "iagentics"
CH = {"iagentics": "8238", "hmg": "8533"}[AMB]
SHOTS = os.path.join(AQUI, "shots"); os.makedirs(SHOTS, exist_ok=True)
falhas = []; erros = []
def ok(c, t):
    print(("  OK    " if c else "  FALHA ") + t)
    if not c:
        falhas.append(t)

viva = json.loads(json.load(open(os.path.join(AQUI, "r28", AMB, "maestro-%s.json" % CH), encoding="utf-8"))["TMaestro"]["Fluxo"])
CASCA = R.montar_casca(R.dd.bloco(viva, "PARSE_External_MiniApp")["jsonata"])
desk = Desk([perfil_row("comp@cliente.com", ["comprador"]), perfil_row("cel@cliente.com", ["gestor"])]); cc = CC(desk, AMB)
HOST = "https://fake-nexo.test"; MIA = HOST + "/mia"
chamadas = []

def nx(email, nome, perfis):
    o = {"nome": nome, "email": email, "op": "4", "alias": "", "perfis": perfis, "frames": {"mia": MIA + "?token=x", "minhas": MIA + "?token=x"}, "ctx": ctx(email, nome), "ok": True}
    return base64.b64encode(json.dumps(o, ensure_ascii=False).encode()).decode()

def handler(route, req, html):
    if req.url.startswith(HOST + "/__shell"):
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
    if req.url.startswith(MIA):
        b = json.loads(req.post_data or "{}"); chamadas.append(b.get("acao") + ":" + str(b.get("op") or ""))
        if b.get("acao") == "PesquisaSatisfacao":
            out = cc(b)
        elif b.get("acao") == "MiaHome":
            out = {"ok": "S", "mia_json": json.dumps({"saudacao": "Ana", "insights": [], "sugestoes": ["Minhas RCs"], "kpis": [{"v": "3", "l": "RCs abertas"}], "resposta": ""})}
        else:
            out = {"ok": "N", "erro": "nao usado no teste"}
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(out), headers={"access-control-allow-origin": "*"})
    return route.fulfill(status=200, body="")

def abrir(br, vw, email, nome, perfis, webdriver_falso=True):
    html = CASCA.replace("{{PARSE_MiniApp.nx_b64}}", nx(email, nome, perfis)).replace("{{PARSE_MiniApp.form_base64}}", base64.b64encode(b"<html><body>form</body></html>").decode())
    ctxb = br.new_context(viewport={"width": vw[0], "height": vw[1]})
    if webdriver_falso:
        ctxb.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>false})")
    pg = ctxb.new_page()
    pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
    pg.route("**/*", lambda r, q: handler(r, q, html) if q.url.startswith(HOST) else r.fulfill(status=200, body=""))
    pg.goto(HOST + "/__shell")
    return ctxb, pg

with sync_playwright() as p:
    br = p.chromium.launch()
    print("== casca %s: popup (1366)" % CH)
    c, pg = abrir(br, (1366, 820), "sol@cliente.com", "Ana Souza", ["solicitante"])
    pg.wait_for_selector("#pq .pq", timeout=15000)
    ok(pg.evaluate("document.activeElement.id") == "pq_t", "foco vai para o titulo do dialogo")
    ok(pg.get_attribute("#pq .pq", "role") == "dialog" and pg.get_attribute("#pq .pq", "aria-modal") == "true", "role=dialog aria-modal")
    ok(pg.evaluate("document.getElementById('lay')&&document.getElementById('lay').closest('[inert]')!==null"), "fundo inerte enquanto a pesquisa esta aberta")
    ok("Ana, como est" in pg.inner_text("#pq_t"), "saudacao com o primeiro nome: " + pg.inner_text("#pq_t"))
    pg.screenshot(path=os.path.join(SHOTS, "r28_pq_passo1_1366.png"))
    pg.click("#pq_nx"); ok(pg.is_visible("#pq_er") and "satisfa" in pg.inner_text("#pq_er"), "sem nota: aviso claro e nao avanca")
    ok(pg.evaluate("document.activeElement.name") == "pq_geral", "foco vai para a pergunta que falta")
    pg.keyboard.press("ArrowRight"); pg.keyboard.press("ArrowRight"); pg.keyboard.press("ArrowRight")
    ok(pg.evaluate("document.querySelector('input[name=pq_geral]:checked')&&document.querySelector('input[name=pq_geral]:checked').value") == "4", "escolhe a nota pelo teclado (setas)")
    pg.click("label:has(input[name=pq_navegacao][value='5'])"); pg.click("label:has(input[name=pq_velocidade][value='3'])")
    pg.click("#pq_nx"); ok("Passo 2 de 3" in pg.inner_text("#pq_passo"), "passo 2: modulos")
    mods = pg.eval_on_selector_all("#pq .pq-mod legend", "e=>e.map(x=>x.textContent)"); ok(len(mods) == 3, "solicitante ve 3 modulos: %s" % mods)
    pg.click("label:has(input[name=pqm_rc][value='4'])"); pg.click("label:has(input[name=pqm_minhas][value='0'])")
    pg.screenshot(path=os.path.join(SHOTS, "r28_pq_passo2_1366.png"))
    pg.click("#pq_vt"); ok(pg.evaluate("document.querySelector('input[name=pq_navegacao]:checked').value") == "5", "Voltar mantem as respostas")
    pg.click("#pq_nx"); ok(pg.evaluate("document.querySelector('input[name=pqm_rc]:checked').value") == "4", "respostas de modulo mantidas")
    pg.click("#pq_nx"); ok("Passo 3 de 3" in pg.inner_text("#pq_passo") and pg.inner_text("#pq_nx") == "Enviar respostas", "passo 3: NPS e comentario")
    pg.click("label:has(input[name=pq_nps][value='9'])"); pg.fill("#pq_com", "Gostei, mas o menu poderia ser mais simples.")
    pg.screenshot(path=os.path.join(SHOTS, "r28_pq_passo3_1366.png"))
    pg.click("#pq_nx"); pg.wait_for_selector(".pq-ok", timeout=10000)
    ok("Obrigado" in pg.inner_text(".pq-ok"), "agradecimento depois de enviar")
    g = desk.puts[-1]; d = json.loads(g["Campo31"])
    ok(d["geral"] == 4 and d["navegacao"] == 5 and d["velocidade"] == 3 and d["nps"] == 9 and d["modulos"] == {"rc": 4, "minhas": 0} and "menu" in d["comentario"], "gravado na T21: %s" % {k: d[k] for k in ("geral", "navegacao", "velocidade", "nps", "modulos")})
    pg.screenshot(path=os.path.join(SHOTS, "r28_pq_ok_1366.png"))
    pg.click("#pq_fc"); ok(pg.query_selector("#pq") is None and pg.evaluate("document.querySelectorAll('[inert]').length") == 0, "Fechar remove o dialogo e devolve o fundo")
    c.close()
    c, pg = abrir(br, (1366, 820), "sol@cliente.com", "Ana Souza", ["solicitante"]); pg.wait_for_timeout(3500)
    ok(pg.query_selector("#pq") is None, "ao entrar de novo (mesmo trimestre) nao aparece"); c.close()

    print("== Escape = agora nao; 'Nao mostrar novamente'")
    c, pg = abrir(br, (1366, 820), "comp@cliente.com", "Carlos Lima", ["comprador", "solicitante"]); pg.wait_for_selector("#pq .pq", timeout=15000)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(500)
    ok(pg.query_selector("#pq") is None and json.loads(desk.puts[-1]["Campo31"])["tipo"] == "adiar", "Esc fecha e adia 24 h"); c.close()
    desk.t21[-1]["Campo29"] = "2020-01-01 10:00:00"
    c, pg = abrir(br, (1366, 820), "comp@cliente.com", "Carlos Lima", ["comprador", "solicitante"]); pg.wait_for_selector("#pq .pq", timeout=15000)
    pg.click("#pq_nx"); pg.click("label:has(input[name=pq_geral][value='3'])"); pg.click("label:has(input[name=pq_navegacao][value='3'])"); pg.click("#pq_nx")
    ok(len(pg.eval_on_selector_all("#pq .pq-mod legend", "e=>e")) == 6, "comprador ve 6 modulos")
    pg.click("#pq_nn"); pg.wait_for_selector(".pq-ok", timeout=10000)
    ok("não será mostrada novamente" in pg.inner_text(".pq-ok"), "confirma 'nao sera mostrada novamente'")
    ok(json.loads(desk.puts[-1]["Campo31"])["tipo"] == "nunca", "flag 'nunca' gravada"); c.close()
    c, pg = abrir(br, (1366, 820), "comp@cliente.com", "Carlos Lima", ["comprador", "solicitante"]); pg.wait_for_timeout(3500)
    ok(pg.query_selector("#pq") is None, "depois de 'nao mostrar novamente' nao aparece mais"); c.close()

    print("== navegador automatizado (regressao) e celular 390")
    c, pg = abrir(br, (1366, 820), "novo@cliente.com", "Novo", ["solicitante"], webdriver_falso=False); pg.wait_for_timeout(3500)
    ok(pg.query_selector("#pq") is None, "com navigator.webdriver a pesquisa nao aparece (regress.py nao e bloqueado)"); c.close()
    c, pg = abrir(br, (390, 780), "cel@cliente.com", "Bia Rocha", ["solicitante", "gestor"]); pg.wait_for_selector("#pq .pq", timeout=15000)
    pg.screenshot(path=os.path.join(SHOTS, "r28_pq_passo1_390.png"))
    ok(pg.evaluate("document.documentElement.scrollWidth") <= 392, "sem rolagem horizontal no celular")
    bb = pg.eval_on_selector("#pq_nx", "e=>{var r=e.getBoundingClientRect();return [r.bottom,r.height,window.innerHeight]}")
    ok(bb[0] <= bb[2] and bb[1] >= 44, "botao Proximo visivel e com 44px+ no celular: %s" % bb)
    pg.click("label:has(input[name=pq_geral][value='5'])"); pg.click("label:has(input[name=pq_navegacao][value='4'])"); pg.click("#pq_nx")
    ok(len(pg.eval_on_selector_all("#pq .pq-mod legend", "e=>e")) == 4, "gestor ve 4 modulos")
    pg.screenshot(path=os.path.join(SHOTS, "r28_pq_passo2_390.png")); c.close()

    print("== Manager: aba Satisfacao")
    st = json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json"), encoding="utf-8"))
    st = dict(st, segredo="x" * 64)
    MGR = HOST + "/mgr"
    _, tpl, _ = R.montar_manager(st, MGR, "Iagentics")
    html = tpl.replace('var TICKET="__TICKET__"', 'var TICKET="4|9999999999|teste"')
    desk2 = Desk([{"Chave": "1", "Campo26": "SATISF:z@h.com", "Campo27": "PesquisaSatisfacao", "Campo28": "Zeca", "Campo29": __import__("time").strftime("%Y-%m-%d 09:00:00"), "Campo30": "2026-T4",
                   "Campo31": json.dumps({"geral": 2, "navegacao": 1, "velocidade": 2, "nps": 3, "modulos": {"rc": 2, "mia": 1}, "comentario": "Travou ao abrir RC", "perfis": ["solicitante"]})}])
    AGS = {"iagentics": Agente(desk), "iagenticshmg": Agente(desk2, "iagenticshmg")}
    ac = []
    def mh(route, req):
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers={"access-control-allow-origin": "*", "access-control-allow-headers": "Content-Type", "access-control-allow-methods": "POST"})
        b = json.loads(req.post_data or "{}"); ac.append(b.get("acao") + ":" + str(b.get("acao_agente") or ""))
        if b.get("acao") == "mgr_ambientes":
            out = {"ok": "S", "ambientes": [{"prefixo": "iagentics", "nome": "IAgentics (dev)"}, {"prefixo": "iagenticshmg", "nome": "Homologacao"}]}
        elif b.get("acao") == "mgr_agente" and b.get("acao_agente") in ("info", "satisfacao"):
            out = AGS[b["prefixo"]](b["acao_agente"], b.get("params") or {})
        else:
            out = {"ok": "N", "erro": "nao usado no teste"}
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"resultado": out}), headers={"access-control-allow-origin": "*"})
    for vw in ((1366, 900), (390, 800)):
        pg = br.new_page(viewport={"width": vw[0], "height": vw[1]})
        pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
        pg.route(MGR + "**", mh)
        SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
        pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:2600px'></iframe></body></html>" % SB)
        pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", "data:text/html;base64," + base64.b64encode(html.encode("utf-8")).decode()); pg.wait_for_timeout(1500)
        fr = pg.frames[1]
        fr.click("#mt_sat"); ok(fr.is_visible("#aba_sat") and not fr.is_visible("#aba_amb"), "aba Satisfacao abre (%dx%d)" % vw)
        ok(fr.evaluate("document.getElementById('sa_amb').options.length") == 3, "select com 'todos' + 2 ambientes")
        fr.click("#b_sat"); fr.wait_for_function("document.getElementById('s_sat').textContent.indexOf('Gerado')>-1", timeout=30000)
        t = fr.inner_text("#sa_out")
        ok("Comparativo entre ambientes" in t and "Homologacao" in t, "comparativo entre ambientes")
        k = fr.inner_text("#sa_out .kpis").replace("\n", " "); print("    KPIs:", k)
        ok(k.startswith("2 respostas (2 usu"), "KPI: 2 respostas = 1 iagentics (o comprador dispensou) + 1 hmg")
        ok("Resumo para o CS" in t and "Precisa de mais aten" in t, "resumo automatico para o CS")
        ok("Travou ao abrir RC" in t, "comentarios listados")
        ok(fr.evaluate("document.querySelectorAll('#sa_out table.hm tbody tr').length") == 3 and fr.evaluate("document.querySelectorAll('#sa_out table.hm thead th').length") == 5, "mapa modulo x ambiente (3 modulos x 2 ambientes + todos + nao uso)")
        if vw[0] == 1366:
            pg.screenshot(path=os.path.join(SHOTS, "r28_mgr_satisfacao_1366.png"), full_page=True)
            fr.select_option("#sa_f", "baixa"); ok("Zeca" in fr.inner_text("#sa_com"), "filtro notas baixas")
            fr.select_option("#sa_amb", "iagenticshmg"); fr.click("#b_sat"); fr.wait_for_function("document.getElementById('s_sat').textContent.indexOf('Gerado')>-1", timeout=30000)
            k1 = fr.inner_text("#sa_out .kpis").replace("\n", " "); print("    KPIs hmg:", k1[:80])
            ok("Comparativo" not in fr.inner_text("#sa_out") and k1.startswith("1 resposta (1 usu"), "um ambiente: sem comparativo, 1 resposta")
            with pg.expect_download() as dl:
                fr.click("button[onclick='csvSat()']")
            cs = open(dl.value.path(), encoding="utf-8-sig").read().splitlines()
            ok(cs[0].startswith("ambiente;prefixo;quando") and len(cs) == 2 and "Travou ao abrir RC" in cs[1], "CSV exportado (%d linhas)" % len(cs))
        else:
            pg.screenshot(path=os.path.join(SHOTS, "r28_mgr_satisfacao_390.png"), full_page=True)
        pg.close()
    br.close()
print("acoes da casca:", sorted(set(chamadas)))
print("acoes do Manager:", sorted(set(ac)))
ok(set(a for a in ac if a.startswith("mgr_agente")) <= {"mgr_agente:info", "mgr_agente:satisfacao"}, "Manager so chama info/satisfacao")
ok(all(r["Campo27"].startswith("PesquisaSatisfacao") for r in desk.puts), "casca so gravou registros da pesquisa")
ok(not erros, "sem erros JS: %s" % erros)
print("FALHAS:", len(falhas), falhas)
sys.exit(1 if falhas else 0)
