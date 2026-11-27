# -*- coding: utf-8 -*-
"""S2: teste AO VIVO da casca publicada (como o Space abre) -> botao Suporte -> abre chamado REAL [TESTE SUPORTE] -> Meus chamados
-> ver -> responder; depois cancela o chamado pelo Suporte. Uso: python s2_teste_live.py iagentics|hmg"""
import os, sys, json, time, requests
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from playwright.sync_api import sync_playwright
import s2_build as sb
from r28_env import amb
from s2_deploy import ticket_mgr, res
A = amb(sys.argv[1] if len(sys.argv) > 1 else "hmg"); st = sb.estado()
F = []; ERR = []
def ok(c, t):
    print(("  OK    " if c else "  FALHA ") + t); F.append(t) if not c else None
d, f = A.pull(st["nexo"][A.prefixo])
html = requests.post(d["TMaestro"]["Token"], json={"prefixo": A.prefixo, "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, timeout=120).text
ok('id="bsup"' in html, "casca publicada tem o botao Suporte")
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads"
cod = ""
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 860})
    pg.on("pageerror", lambda e: ERR.append(str(e)[:200]))
    pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:850px'></iframe></body></html>" % SB)
    pg.eval_on_selector("#f", "(e,h)=>{e.srcdoc=h}", html); pg.wait_for_timeout(4000)
    fr = pg.frames[1]
    ok(fr.is_visible("#bsup"), "botao Suporte visivel ao lado da logo")
    fr.evaluate("()=>{var p=document.getElementById('pq');if(p&&window.pqFechar){PQ.ocup=false;pqFechar()}}")
    fr.click("#bsup"); fr.wait_for_selector("#sup .sup")
    fr.click("label:has(input[value=duvida])"); fr.select_option("#sup_ur", "baixa")
    fr.fill("#sup_ti", "[TESTE SUPORTE] teste ao vivo do botao"); fr.fill("#sup_de", "Teste automatico ao vivo do botao Suporte do Nexo. Sera cancelado em seguida.")
    t0 = time.time(); fr.click("#sup_e"); fr.wait_for_selector(".sup-ok", timeout=90000)
    txt = fr.inner_text(".sup-ok"); cod = txt.split("Chamado ")[1].split(" ")[0] if "Chamado " in txt else ""
    ok(bool(cod), "chamado aberto pelo botao em %.1fs: %s" % (time.time() - t0, txt.replace("\n", " ")[:140]))
    pg.screenshot(path=os.path.join(AQUI, "shots", "s2_live_%s_aberto.png" % A.prefixo))
    fr.click("#sup_vm"); fr.wait_for_selector(".sup-it", timeout=60000)
    ok(cod in fr.inner_text(".sup-l"), "Meus chamados mostra o novo")
    fr.click(".sup-it[data-cod='%s']" % cod); fr.wait_for_selector(".sup-h2 li", timeout=60000)
    ok("Categorizado" in fr.inner_text(".sup-h2") or len(fr.query_selector_all(".sup-h2 li")) >= 1, "historico do chamado aparece")
    fr.fill("#sup_rp", "Resposta de teste pelo botao."); fr.click("#sup_ev"); fr.wait_for_function("document.getElementById('sup_m')&&/enviada/.test(document.getElementById('sup_m').textContent)", timeout=60000)
    ok(True, "resposta do usuario enviada")
    pg.screenshot(path=os.path.join(AQUI, "shots", "s2_live_%s_ver.png" % A.prefixo))
    br.close()
if cod:
    v = res(requests.post(st["sup_url"], json={"acao": "tk_ver", "cod": cod, "ticket": ticket_mgr()}, timeout=120).json())
    ok(v.get("ok") == "S" and v["ticket"]["prefixo"] == A.prefixo and any("Resposta de teste" in h["texto"] for h in v.get("historico") or []), "Manager ve o chamado do ambiente %s com a resposta" % A.prefixo)
    r = res(requests.post(st["sup_url"], json={"acao": "tk_mover", "cod": cod, "etapa": "cancelado", "mensagem": "Chamado de teste cancelado.", "notificar": "N", "ticket": ticket_mgr()}, timeout=120).json())
    ok(r.get("ok") == "S", "chamado de teste cancelado")
ok(not ERR, "sem erros JS: %s" % ERR)
print("\n%d falha(s); chamado %s" % (len(F), cod)); sys.exit(1 if F else 0)
