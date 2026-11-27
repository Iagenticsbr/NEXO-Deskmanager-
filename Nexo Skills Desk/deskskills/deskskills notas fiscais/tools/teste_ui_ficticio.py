# -*- coding: utf-8 -*-
"""Teste de interface OFFLINE: carrega a base ficticia no sandbox (teste_ficticio.py), abre a pagina real no Chromium e
responde as chamadas da tela com o codigo dos Maestros rodando no sandbox. Percorre o Relatorio de insights, a recomendacao
com evidencias e a conferencia de um PDF so no campo em duvida. Prints em relatorio_teste/telas/.
Uso: python tools/teste_ui_ficticio.py"""
import os, sys, json, time, runpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["NXS_IMPORT"] = "1"
G = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "teste_ficticio.py"), run_name="teste_ficticio")
SB, RAIZ = G["SB"], G["RAIZ"]
from playwright.sync_api import sync_playwright

# um PDF novo com o CNPJ borrado, para a tela de conferencia
p = {"emit": G["cnpj"](67708090), "emit_nome": "Metrologia Sul Ltda", "data": G["mes"](0, 6), "numero": 5120, "valor": 4100.0,
     "desc": "Calibracao de torquimetros com certificado RBC", "cod": "14.06", "cod_txt": "Calibracao"}
ruim = p["emit"][:9] + str((int(p["emit"][9]) + 4) % 10) + p["emit"][10:]
SB.registrar_doc("Número da Nota: %08d" % p["numero"], G["verdade_nfse"](p, doc_lido=ruim))
r = G["enviar_pdf"]("pdf_ui.pdf", G["nfse_txt"](p, cnpj_impresso=ruim))
assert (r.get("nota") or {}).get("status") == "conferencia", r

SH = os.path.join(RAIZ, "relatorio_teste", "telas")
os.makedirs(SH, exist_ok=True)
html = open(os.path.join(RAIZ, "embeds", "pagina.html"), encoding="utf-8").read()
for ph, m in (("__URL_API__", "api"), ("__URL_RECEBIMENTO__", "recebimento"), ("__URL_MOTOR__", "motor"), ("__URL_DECISOES__", "decisoes"), ("__URL_CERT__", "certificado")):
    html = html.replace(ph, "https://sandbox.local/maestro/" + m)
html = html.replace("__TICKET__", SB.ticket("4", "4"))
erros, falhas, passos = [], [], []


def responder(route, request):
    if request.url.endswith("/app"):
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
        return
    mod = request.url.rstrip("/").rsplit("/", 1)[-1]
    try:
        corpo = json.loads(request.post_data or "{}")
    except Exception:
        corpo = {}
    if mod == "certificado":
        res = {"ok": "N", "erro": "sandbox sem certificado"}
    else:
        res = SB.chamar({"decisoes": "api"}.get(mod, mod), corpo)
    route.fulfill(status=200, content_type="application/json", body=json.dumps(res, ensure_ascii=False))


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for larg, alt in ((1366, 900), (390, 844)):
        pg = b.new_page(viewport={"width": larg, "height": alt})
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.on("console", lambda m: erros.append(m.text) if m.type == "error" and "fonts.g" not in m.text else None)
        pg.route("https://sandbox.local/**", responder)
        pg.goto("https://sandbox.local/app")

        def esperar(sel, t=60000):
            pg.wait_for_selector(sel, timeout=t)
            time.sleep(0.6)

        def shot(nome, cheia=False):
            pg.screenshot(path=os.path.join(SH, "%s_%d.png" % (nome, larg)), full_page=cheia)
            passos.append("%s_%d" % (nome, larg))
        esperar("#miaIns .icard, #miaIns .erro")
        if larg == 390:
            pg.click("#btMenu"); time.sleep(0.4)
        pg.click(".side >> text=Relatório de insights")
        esperar("#app .rel-top")
        shot("insights", True)
        txt = pg.inner_text("#app").lower()
        for marca in ("Relatório executivo", "Destaques", "Prioridades", "Insights", "Oportunidades com evidências", "Qualidade dos dados"):
            if marca.lower() not in txt:
                falhas.append("tela de insights sem '%s' (%d)" % (marca, larg))
        if larg == 390:
            if pg.evaluate("document.documentElement.scrollWidth") > 392:
                falhas.append("rolagem horizontal no celular (insights)")
            break
        pg.eval_on_selector("#app .rec", "e=>e.click()")
        esperar(".drawer.aberto h2")
        time.sleep(0.8)
        shot("recomendacao_evidencias", True)
        dt = pg.inner_text(".drawer")
        for marca in ("Evidências nas notas", "Riscos e cuidados", "Próximos passos"):
            if marca not in dt:
                falhas.append("recomendação sem '%s'" % marca)
        pg.keyboard.press("Escape"); time.sleep(0.4)
        pg.click(".side >> text=Banco de notas"); esperar("#app .abas")
        pg.click(".abas >> text=Com problema"); esperar("#app tr.cl")
        pg.eval_on_selector("#app tr.cl", "e=>e.click()"); esperar(".drawer.aberto h2")
        time.sleep(0.6)
        shot("nota_pdf_camadas", True)
        if "Leitura do PDF em camadas" not in pg.inner_text(".drawer"):
            falhas.append("nota de PDF sem a seção de camadas")
        pg.click(".drawer >> text=Corrigir e confirmar"); esperar(".modal.aberto fieldset")
        shot("conferencia_so_duvida")
        n_campos = pg.eval_on_selector_all(".modal.aberto fieldset", "e=>e.length")
        if n_campos != 1:
            falhas.append("conferência pediu %d campos (esperado 1: CNPJ)" % n_campos)
        pg.check(".modal.aberto input[value=__outro]")
        pg.fill(".modal.aberto input[id^=cfo_]", p["emit"])
        pg.click(".modal.aberto button.pri")
        pg.wait_for_selector("#toast", state="visible", timeout=30000)
        toast = pg.inner_text("#toast")
        shot("conferencia_ok")
        if "no gasto" not in toast:
            falhas.append("conferência não colocou a nota no gasto: %s" % toast)
        pg.click(".side >> text=Recomendações"); esperar("#app .rec, #app .vazio"); shot("recs")
    b.close()
print("telas:", passos)
print("erros JS:", erros or "nenhum")
print("falhas:", falhas or "nenhuma")
sys.exit(1 if erros or falhas else 0)
