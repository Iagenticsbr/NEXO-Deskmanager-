# -*- coding: utf-8 -*-
"""cvhhmg: abre o NEXO (98272) como o Portal do Solicitante abre (usuario_cod + cliente_cod) para alguns dos 38
e tira print. NAO envia formulario."""
import sys, os, json, base64, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__)); SH = os.path.join(AQUI, "prints"); os.makedirs(SH, exist_ok=True)
A = Amb("cvhhmg"); A.login()
d = A.um("/EmbedMaestro", "000005")["TEmbedMaestro"]
url = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=" + d["TokenMaestro"]
pessoas = json.load(open(os.path.join(AQUI, "sonda2.json"), encoding="utf-8"))["pessoas"]
alvos = [p for p in pessoas if p["email"] in sys.argv[1:]] or [pessoas[0], pessoas[7], pessoas[28]]
SB = "allow-forms allow-scripts allow-popups-to-escape-sandbox allow-popups allow-modals allow-downloads allow-same-origin"
res = []
with sync_playwright() as p:
    br = p.chromium.launch()
    for alvo in alvos:
        u = alvo["achados"][0]
        body = {"prefixo": "cvhhmg", "usuario_cod": str(u["Chave"]), "cliente_cod": "705", "idioma": "pt_br", "modo_escuro": "0"}
        r = requests.post(url, json=body, timeout=180)
        try:
            j = r.json(); j = j.get("resultado", j) if isinstance(j, dict) else j
            b64 = (j.get("form_base64") or j.get("base64") or "") if isinstance(j, dict) else ""
            html = base64.b64decode(b64).decode("utf-8") if b64 else r.text
        except Exception:
            html = r.text
        erros = []
        pg = br.new_page(viewport={"width": 1366, "height": 900})
        pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
        pg.set_content("<html><body style='margin:0'><iframe id=f sandbox='%s' style='border:0;width:100%%;height:890px'></iframe></body></html>" % SB)
        pg.eval_on_selector("#f", "(e,h)=>{e.srcdoc=h}", html); pg.wait_for_timeout(6000)
        fr = pg.frames[1]
        info = fr.evaluate("()=>({titulo:document.title, texto:document.body.innerText.slice(0,600)})")
        nome = alvo["email"].split("@")[0]
        arq = os.path.join(SH, "nexo_portal_%s.png" % nome)
        pg.screenshot(path=arq)
        texto = info.get("texto", "")
        res.append({"email": alvo["email"], "usuario": u["Chave"], "status_http": r.status_code, "titulo": info.get("titulo"),
                    "mostra_nome_ou_email": (alvo["email"] in texto.lower()) or (alvo["nome"].split()[0].lower() in texto.lower()),
                    "bloqueio": "Portal do Solicitante" in texto or "Não foi possível" in texto, "erros_js": erros, "print": arq, "inicio": texto[:220]})
        pg.close()
    br.close()
print(json.dumps(res, ensure_ascii=False, indent=1))
