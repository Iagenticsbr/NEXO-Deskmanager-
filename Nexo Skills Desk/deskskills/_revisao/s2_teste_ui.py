# -*- coding: utf-8 -*-
"""S2: teste de UI LOCAL (Chromium) do botao Suporte na casca real e da aba Tickets do Manager, com backend simulado. Nada vai para a Desk.
Uso: python s2_teste_ui.py"""
import os, sys, json, base64, re, time
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from playwright.sync_api import sync_playwright
import s2_build as sb
import r28_deploy as R
SHOTS = os.path.join(AQUI, "shots"); os.makedirs(SHOTS, exist_ok=True)
F = []; ERR = []
def ok(c, t):
    print(("  OK    " if c else "  FALHA ") + t); F.append(t) if not c else None
HOST = "https://fake.test"; AG = HOST + "/agente"; SUPU = HOST + "/sup"
antes = open(os.path.join(AQUI, "s1_live", "iagenticshmg_8533_PARSE_External_MiniApp.txt"), encoding="utf-8").read()
CASCA = sb.casca(antes, AG + "?token=iagenticshmg.8571.x")
pedidos = []
TKS = {}
def ag(b):
    pedidos.append(b)
    if b.get("sup") == "abrir":
        TKS["1026-000099"] = {"cod": "1026-000099", "titulo": b["titulo"], "tipo_nome": "Algo", "etapa": "novo", "etapa_nome": "Novo", "criado": time.strftime("%Y-%m-%d %H:%M:%S"), "prioridade": "P2"}
        return {"ok": "S", "cod": "1026-000099", "prioridade": "P2", "diagnostico_automatico": "S", "email": "ana@cliente.com"}
    if b.get("sup") == "meus":
        return {"ok": "S", "tickets": list(TKS.values()) + [{"cod": "1026-000050", "titulo": "Resolvido antigo", "tipo_nome": "Dúvida", "etapa": "resolvido", "etapa_nome": "Resolvido", "criado": "2026-10-01 10:00:00", "prioridade": "P4"}]}
    if b.get("sup") == "ver":
        t = TKS.get(b["cod"]) or {"cod": b["cod"], "titulo": "Resolvido antigo", "tipo_nome": "Dúvida", "etapa": "resolvido", "etapa_nome": "Resolvido", "criado": "2026-10-01 10:00:00", "prioridade": "P4"}
        return {"ok": "S", "ticket": t, "historico": [{"quando": "2026-10-16 10:00:00", "texto": "Seu chamado foi aberto.\n<script>alert(1)</script>", "status": "Aguardando Atendimento", "quem": "Suporte", "origem": "suporte"}]}
    if b.get("sup") == "responder":
        return {"ok": "S", "ticket": {}}
    return {"ok": "N", "erro": "?"}
def nx(perfis):
    o = {"nome": "Ana Souza", "email": "ana@cliente.com", "op": "4", "alias": "", "perfis": perfis, "frames": {"mia": HOST + "/mia?token=iagenticshmg.8545.x", "apr": HOST + "/apr?token=iagenticshmg.8545.x"}, "ctx": "abc.def", "ok": True}
    return base64.b64encode(json.dumps(o).encode()).decode()
def rota(route, req, html):
    u = req.url
    if u.startswith(HOST + "/__shell"):
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
    if u.startswith(AG):
        return route.fulfill(status=200, content_type="application/json", body=json.dumps({"resultado": ag(json.loads(req.post_data or "{}"))}), headers={"access-control-allow-origin": "*"})
    if u.startswith(HOST + "/mia"):
        b = json.loads(req.post_data or "{}")
        out = {"ok": "S", "mia_json": json.dumps({"saudacao": "Ana", "insights": [], "sugestoes": [], "kpis": [], "resposta": ""})} if b.get("acao") == "MiaHome" else {"ok": "N"}
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(out), headers={"access-control-allow-origin": "*"})
    return route.fulfill(status=200, content_type="text/html", body="<html><body>tela</body></html>")
with sync_playwright() as p:
    br = p.chromium.launch()
    print("== casca: botao Suporte")
    html = CASCA.replace("{{PARSE_MiniApp.nx_b64}}", nx(["solicitante"])).replace("{{PARSE_MiniApp.form_base64}}", base64.b64encode(b"<html><body>form</body></html>").decode())
    for vw in ((1366, 820), (390, 780)):
        c = br.new_context(viewport={"width": vw[0], "height": vw[1]}); pg = c.new_page()
        pg.on("pageerror", lambda e: ERR.append(str(e)[:200])); pg.on("dialog", lambda d: (ERR.append("alert:" + d.message), d.dismiss()))
        pg.route("**/*", lambda r, q: rota(r, q, html)); pg.goto(HOST + "/__shell"); pg.wait_for_timeout(800)
        ok(pg.is_visible("#bsup"), "botao Suporte visivel (%dx%d)" % vw)
        bb = pg.eval_on_selector("#bsup", "e=>{var r=e.getBoundingClientRect(),l=document.getElementById('bh').getBoundingClientRect();return [r.left-l.right,r.top,r.height,r.width]}")
        ok(0 <= bb[0] < 40 and bb[2] >= 36, "fica ao lado da logo (distancia %dpx, altura %dpx)" % (bb[0], bb[2]))
        if vw[0] == 1366:
            ok(pg.inner_text("#bsup").strip() == "Suporte" and pg.get_attribute("#bsup", "aria-label"), "rotulo visivel 'Suporte' + aria-label")
            pg.screenshot(path=os.path.join(SHOTS, "s2_casca_botao_1366.png"), clip={"x": 0, "y": 0, "width": 700, "height": 60})
        pg.click("#bsup"); pg.wait_for_selector("#sup .sup")
        ok(pg.get_attribute("#sup .sup", "role") == "dialog" and pg.get_attribute("#sup .sup", "aria-modal") == "true" and pg.evaluate("document.activeElement.id") == "sup_t", "dialogo acessivel com foco no titulo")
        ok(pg.evaluate("document.getElementById('lay').closest('[inert]')!==null"), "fundo inerte")
        ok(pg.evaluate("document.documentElement.scrollWidth") <= vw[0] + 2, "sem rolagem horizontal")
        pg.screenshot(path=os.path.join(SHOTS, "s2_casca_form_%d.png" % vw[0]))
        pg.click("#sup_e"); ok("título" in pg.inner_text("#sup_m") and pg.evaluate("document.activeElement.id") == "sup_ti", "validacao: titulo obrigatorio e foco no campo")
        pg.fill("#sup_ti", "Não consigo aprovar a RC"); pg.click("#sup_e"); ok("Descreva" in pg.inner_text("#sup_m"), "validacao: descricao obrigatoria")
        pg.click("label:has(input[value=bug])"); pg.select_option("#sup_ur", "alta")
        pg.fill("#sup_de", "Cliquei em aprovar e apareceu erro 500 na tela de aprovações.")
        pg.click("#sup_e"); pg.wait_for_selector(".sup-ok", timeout=8000)
        ok("1026-000099" in pg.inner_text(".sup-ok") and "e-mail" in pg.inner_text(".sup-ok"), "sucesso: codigo do chamado e aviso de e-mail")
        ab = [x for x in pedidos if x.get("sup") == "abrir"][-1]
        ok(ab["tipo"] == "bug" and ab["urgencia"] == "alta" and ab["ctx"] == "abc.def" and ab["tela"] == "home" and ab["navegador"], "envia tipo, urgencia, sessao (ctx), tela e navegador")
        pg.click("#sup_vm"); pg.wait_for_selector(".sup-it")
        ok(len(pg.query_selector_all(".sup-it")) == 2 and "Aguardando você" not in pg.inner_text(".sup-l"), "Meus chamados lista 2")
        pg.click(".sup-it[data-cod='1026-000050']"); pg.wait_for_selector(".sup-h2 li")
        ok("<script>" in pg.inner_text(".sup-h2") and not [e for e in ERR if "alert" in e], "historico escapa HTML (sem execucao)")
        ok("reabrir" in pg.inner_text("label[for=sup_rp]").lower(), "chamado resolvido oferece reabrir")
        pg.fill("#sup_rp", "Voltou a acontecer"); pg.click("#sup_ev"); pg.wait_for_timeout(600)
        ok([x for x in pedidos if x.get("sup") == "responder"] and [x for x in pedidos if x.get("sup") == "responder"][-1]["cod"] == "1026-000050", "responder envia o codigo certo")
        if vw[0] == 1366:
            pg.screenshot(path=os.path.join(SHOTS, "s2_casca_ver_1366.png"))
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        ok(pg.query_selector("#sup") is None and pg.evaluate("document.querySelectorAll('[inert]').length") == 0 and pg.evaluate("document.activeElement.id") == "bsup", "Esc fecha, devolve o fundo e o foco ao botao")
        c.close()

    print("== Manager: aba Tickets")
    mg = dict(json.load(open(os.path.join(AQUI, "r20_inv", "migrador_deploy.json"), encoding="utf-8")), segredo="x" * 64)
    MGR = HOST + "/mgr"
    page = open(os.path.join(AQUI, "r20_migrador_page.html"), encoding="utf-8").read()
    tpl = R.js_ascii(page.replace("__SELF_URL__", MGR).replace("__PREFIXO_ORIGEM__", "Iagentics").replace("__SUP_URL__", SUPU))
    hm = tpl.replace('var TICKET="__TICKET__"', 'var TICKET="4|9999999999|teste"')
    agora = "2026-10-16 15:00:00"
    def tkt(cod, et, pr, cri, **kw):
        t = {"cod": cod, "prefixo": kw.get("prefixo", "iagenticshmg"), "titulo": kw.get("titulo", "Ticket " + cod), "tipo": "bug", "tipo_nome": "Bug", "urgencia": "alta", "prioridade": pr, "etapa": et,
             "etapa_nome": {"novo": "Novo", "triagem": "Triagem", "aprovacao": "Aguardando aprovação", "resolvido": "Resolvido", "validacao": "Validação com o cliente"}[et], "criado": cri, "atualizado": cri,
             "email": "ana@cliente.com", "nome": "Ana", "responsavel": kw.get("resp", ""), "responsavel_nome": "Ronaldo Bueno" if kw.get("resp") else "", "primeira_resposta": kw.get("pr1", ""),
             "resolvido_em": kw.get("res", ""), "reaberto": 0, "diag_em": kw.get("dg", ""), "diag_confianca": "alta" if kw.get("dg") else "", "fix_estado": kw.get("fx", ""), "tela_nome": "Aprovações", "status_nome": ""}
        return t
    L = [tkt("1026-000101", "novo", "P1", "2026-10-15 09:00:00"), tkt("1026-000102", "triagem", "P3", "2026-10-16 14:00:00", resp="4", pr1="2026-10-16 14:10:00", dg="2026-10-16 14:01:00"),
         tkt("1026-000103", "aprovacao", "P2", "2026-10-16 11:00:00", resp="4", pr1="2026-10-16 11:20:00", dg="2026-10-16 11:02:00", fx="proposto", titulo="Erro 500 ao aprovar"),
         tkt("1026-000104", "resolvido", "P3", "2026-10-14 10:00:00", res="2026-10-14 16:00:00", pr1="2026-10-14 10:30:00", prefixo="iagentics")]
    DET = dict(L[2], descricao="Cliquei em aprovar e deu erro 500.", ev=[{"q": "2026-10-16 11:00:00", "quem": "Ana", "o": "Ticket aberto"}],
               diag={"em": "2026-10-16 11:02:00", "por": "Agente automático", "confianca": "alta", "causa_provavel": "Falha no Maestro X bloco PARSE_Aprovar", "resumo_cliente": "Identificamos uma falha",
                     "achados": [{"maestro": "8545", "nome": "Nexo - Central de Compradores", "bloco": "PARSE_Aprovar", "acao": "Aprovar", "quando": "2026-10-16 10:59:00", "minutos_antes": 1, "detalhe": "500-KeyError 'valor'"}],
                     "teste_tela": {"ok": "S", "ms": 900}, "tabelas_bloqueadas": [], "riscos": [], "analisados": [{"nome": "CC", "maestro": "8545", "falhas": 1, "amostra": 12}], "duracao_s": 30},
               fix={"estado": "proposto", "maestro": "8545", "nome": "Nexo - Central de Compradores", "bloco": "PARSE_Aprovar", "tipo": "python", "risco": "baixo", "causa": "campo valor ausente",
                    "explicacao": "usa get com padrao", "checks": ["Python compila", "reversível"], "diff": [{"linha": 40, "antes": "  x = 1", "remove": "  v = d['valor']", "adiciona": "  v = d.get('valor') or 0", "depois": "  y = 2"}],
                    "hmg": None, "n_edits": 1})
    sup_ped = []
    def sup(route, req):
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers={"access-control-allow-origin": "*", "access-control-allow-headers": "Content-Type"})
        b = json.loads(req.post_data or "{}"); sup_ped.append(b)
        a = b.get("acao")
        if a == "tk_lista":
            out = {"ok": "S", "tickets": L, "etapas": [{"id": e, "nome": n} for e, n in (("novo", "Novo"), ("diagnostico", "Diagnóstico"), ("triagem", "Triagem"), ("correcao", "Em correção"), ("aprovacao", "Aguardando aprovação"), ("validacao", "Validação com o cliente"), ("resolvido", "Resolvido"), ("cancelado", "Cancelado"))],
                   "tipos": {"bug": "Bug", "duvida": "Dúvida"}, "sla": {"P1": [1, 8], "P2": [4, 16], "P3": [8, 40], "P4": [16, 0]}, "equipe": ["4"], "operadores": [{"cod": "4", "nome": "Ronaldo Bueno", "email": "r@x", "grupo": "Sistemas"}, {"cod": "5", "nome": "Alan Rosa", "email": "a@x", "grupo": "Sistemas"}], "agora": agora}
        elif a == "tk_ver":
            out = {"ok": "S", "ticket": DET, "historico": [{"quando": "2026-10-16 11:02:00", "texto": "Identificamos uma falha", "status": "Andamento", "quem": "Ronaldo", "origem": "suporte", "interna": "Diagnóstico automático..."}], "comentarios": []}
        elif a == "tk_config":
            out = {"ok": "S", "config": {"equipe": ["4"], "observadores": ["4"], "sla": {"P1": [1, 8], "P2": [4, 16], "P3": [8, 40], "P4": [16, 0]}, "homologacao": {"iagentics": "iagenticshmg"}, "limite_dia": 10},
                   "operadores": [{"cod": "4", "nome": "Ronaldo Bueno", "email": "r@x", "grupo": "Sistemas"}, {"cod": "5", "nome": "Alan Rosa", "email": "a@x", "grupo": "Sistemas"}],
                   "ambientes": [{"prefixo": "iagentics", "nome": "IAgentics"}, {"prefixo": "iagenticshmg", "nome": "HMG"}], "corretores": ["iagentics", "iagenticshmg"]}
        else:
            out = {"ok": "S", "fix": DET["fix"], "ticket": DET}
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"resultado": out}), headers={"access-control-allow-origin": "*"})
    def mgr(route, req):
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers={"access-control-allow-origin": "*", "access-control-allow-headers": "Content-Type"})
        b = json.loads(req.post_data or "{}")
        out = {"ok": "S", "ambientes": [{"prefixo": "iagentics", "nome": "IAgentics"}, {"prefixo": "iagenticshmg", "nome": "HMG"}]} if b.get("acao") == "mgr_ambientes" else {"ok": "N", "erro": "nao usado"}
        route.fulfill(status=200, content_type="application/json", body=json.dumps({"resultado": out}), headers={"access-control-allow-origin": "*"})
    for vw in ((1366, 900), (390, 800)):
        pg = br.new_page(viewport={"width": vw[0], "height": vw[1]})
        pg.on("pageerror", lambda e: ERR.append(str(e)[:200]))
        pg.route(SUPU + "**", sup); pg.route(MGR + "**", mgr)
        SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
        pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:3200px'></iframe></body></html>" % SB)
        pg.eval_on_selector("#f", "(e,u)=>{e.src=u}", "data:text/html;base64," + base64.b64encode(hm.encode("utf-8")).decode()); pg.wait_for_timeout(1500)
        fr = pg.frames[1]
        ok(fr.is_visible("#mt_tkt") and fr.inner_text("#mt_tkt") == "Tickets", "aba Tickets no menu (%dx%d)" % vw)
        fr.click("#mt_tkt"); fr.wait_for_function("document.getElementById('k_s').textContent.indexOf('ticket')>-1", timeout=10000)
        k = fr.inner_text("#k_kpis").replace("\n", " "); print("    KPIs:", k)
        ok(k.startswith("3 abertos 2 abertos P1/P2"), "KPIs: 3 abertos, 2 P1/P2")
        ok("SLA estourado" in k and re.search(r"(\d+) com SLA estourado", k).group(1) == "1", "1 ticket com SLA estourado (P1 sem resposta desde ontem)")
        cols = fr.eval_on_selector_all(".kcol h3", "e=>e.map(x=>x.textContent)"); print("    colunas:", cols)
        ok(len(cols) == 6 and "Resolvido" not in " ".join(cols), "pipeline com 6 etapas abertas (resolvidos ocultos por padrao)")
        ok(fr.evaluate("document.querySelectorAll('.kcard').length") == 3, "3 cards no pipeline")
        if vw[0] == 1366:
            pg.screenshot(path=os.path.join(SHOTS, "s2_mgr_pipeline_1366.png"), full_page=False)
        fr.click("text=Erro 500 ao aprovar"); fr.wait_for_selector("#k_det_t")
        d = fr.inner_text("#k_det")
        ok("Falha no Maestro X" in d and "PARSE_Aprovar" in d and "Aprovar e aplicar em produção" in d, "detalhe: diagnostico, achado e botao de aprovar o Auto Fix")
        ok(fr.evaluate("document.querySelector('.kdiff del').textContent.indexOf(\"- \")===0 && document.querySelector('.kdiff ins').textContent.indexOf('+ ')===0"), "diff com linhas removidas (-) e adicionadas (+)")
        ok(fr.evaluate("document.querySelectorAll('#k_det .steps li').length") == 7, "stepper com as etapas do ticket")
        if vw[0] == 1366:
            fr.evaluate("document.getElementById('k_det').scrollIntoView()"); pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(SHOTS, "s2_mgr_detalhe_1366.png"), full_page=True)
            fr.select_option("#kd_et", "correcao"); fr.fill("#kd_msg", "Estamos corrigindo."); fr.click("text=Salvar etapa"); fr.wait_for_timeout(600)
            m = [x for x in sup_ped if x.get("acao") == "tk_mover"][-1]
            ok(m["etapa"] == "correcao" and m["mensagem"] == "Estamos corrigindo." and m["notificar"] == "S" and m["ticket"].startswith("4|"), "mover etapa envia etapa, mensagem, notificar e ticket")
            fr.click("#mt_tkt"); fr.click("text=Erro 500 ao aprovar"); fr.wait_for_selector("#kd_op")
            fr.select_option("#kd_op", "4"); fr.click("text=Atribuir"); fr.wait_for_timeout(500)
            ok([x for x in sup_ped if x.get("acao") == "tk_atribuir"][-1]["operador"] == "4", "atribuir operador")
            pg.once("dialog", lambda dl: dl.accept("APLICAR")); fr.click("text=Aprovar e aplicar em produção"); fr.wait_for_timeout(800)
            pp = [x for x in sup_ped if x.get("acao") == "tk_fix_prod"]
            ok(pp and pp[-1]["confirmacao"] == "APLICAR", "Aprovar em produção pede a palavra APLICAR")
            n0 = len([x for x in sup_ped if x.get("acao") == "tk_fix_prod"])
            fr.wait_for_selector("text=Aprovar e aplicar em produção"); pg.once("dialog", lambda dl: dl.accept("nao")); fr.click("text=Aprovar e aplicar em produção"); fr.wait_for_timeout(500)
            ok(len([x for x in sup_ped if x.get("acao") == "tk_fix_prod"]) == n0, "sem a palavra APLICAR nada e enviado")
            fr.click("#k_vl"); ok(fr.evaluate("document.querySelectorAll('#k_out tbody tr').length") == 3, "visao Lista")
            fr.check("#k_fech"); ok(fr.evaluate("document.querySelectorAll('#k_out tbody tr').length") == 4, "mostrar resolvidos")
            fr.select_option("#k_amb", "iagentics"); ok(fr.evaluate("document.querySelectorAll('#k_out tbody tr').length") == 1, "filtro por ambiente")
            with pg.expect_download() as dl:
                fr.click("button[onclick='tkCsv()']")
            cs = open(dl.value.path(), encoding="utf-8-sig").read().splitlines()
            ok(cs[0].startswith("codigo;ambiente;titulo") and len(cs) == 2, "CSV exportado (%d linhas)" % len(cs))
            fr.click("text=Equipe e SLA"); fr.wait_for_selector("#k_cfg_t")
            ok(fr.evaluate("document.querySelectorAll('.kc_eq').length") == 2 and "iagenticshmg" in fr.inner_text("#k_cfg"), "config: operadores, SLA, homologacao e corretores")
            fr.check(".kc_eq[value='5']"); fr.click("#k_cfg >> text=Salvar"); fr.wait_for_timeout(500)
            sv = [x for x in sup_ped if x.get("acao") == "tk_config" and x.get("salvar")][-1]["salvar"]
            ok(sv["equipe"] == ["4", "5"] and sv["sla"]["P1"] == [1, 8] and sv["homologacao"] == {"iagentics": "iagenticshmg"}, "config salva equipe, SLA e homologacao")
        else:
            ok(fr.evaluate("document.documentElement.scrollWidth") <= 392, "sem rolagem horizontal no celular")
            pg.screenshot(path=os.path.join(SHOTS, "s2_mgr_detalhe_390.png"), full_page=True)
        pg.close()
    br.close()
ok(not ERR, "sem erros JS: %s" % ERR)
print("\n%d falha(s)" % len(F)); sys.exit(1 if F else 0)
