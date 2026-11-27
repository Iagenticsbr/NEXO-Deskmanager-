# -*- coding: utf-8 -*-
"""R23 (leitura): confere o solicitante criado no hmg e abre a casca + o formulario de RC do hmg no Chromium (sem enviar)."""
import sys, os, json, re, base64, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
A = Amb("hmg"); A.login()
api = lambda p, b: requests.post("https://api.desk.ms" + p, headers={"Authorization": A.tok, "Content-Type": "application/json"}, json=b, timeout=60).json()
u = api("/Usuarios/lista", {"Pesquisa": "ronaldo.bueno@iagentics.com.br", "Ativo": "S", "Colunas": {"Chave": "on", "CodigoCliente": "on", "Cliente": "on", "Email": "on", "Nome": "on"}, "Ordem": []})
print("solicitante no hmg:", [(x.get("Chave"), x.get("Email"), x.get("Cliente")) for x in u.get("root") or []])
for x in (u.get("root") or [])[:1]:
    t = api("/Usuarios", {"Chave": str(x["Chave"])}); t = t.get("TUsuario") or t.get("TCliente") or {}
    print("  detalhe:", {k: t.get(k) for k in ("Nome", "Sobrenome", "Cliente", "Departamento", "Local")})
chave = [m["Chave"] for m in A.lista("/Maestro") if m.get("Nome") == "NEXO"][0]
d, f = A.pull(chave)
html = requests.post(d["TMaestro"]["Token"], json={"prefixo": A.prefixo, "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, timeout=120).text
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
erros = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 860})
    pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
    pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:850px'></iframe></body></html>" % SB)
    pg.eval_on_selector("#f", "(e,h)=>{e.srcdoc=h}", html); pg.wait_for_timeout(5000)
    fr = pg.frames[1]
    print("menu:", fr.evaluate("()=>Array.from(document.querySelectorAll('.ni')).map(b=>b.textContent.trim()).filter(Boolean).slice(0,20)"))
    fr.evaluate("()=>{var b=Array.from(document.querySelectorAll('.ni')).find(x=>/Abrir RC/.test(x.textContent));b&&b.click()}")
    pg.wait_for_timeout(6000)
    ff = [x for x in pg.frames if x not in (pg.main_frame, fr)]
    info = "sem frame do formulario"
    for x in ff:
        try:
            info = x.evaluate("()=>({titulo:document.title, solicitante:(document.querySelector('[name=solicitante],#solicitante,[name=nome_solicitante]')||{}).value||'', email:(document.querySelector('[type=email],[name=email]')||{}).value||'', texto:document.body.innerText.slice(0,200)})")
            if info.get("titulo"): break
        except Exception as e:
            info = str(e)[:100]
    print("formulario:", json.dumps(info, ensure_ascii=False)[:500])
    pg.screenshot(path=os.path.join(AQUI, "shots", "r23_hmg_abrir_rc_1366.png"))
    br.close()
print("erros JS:", erros)
