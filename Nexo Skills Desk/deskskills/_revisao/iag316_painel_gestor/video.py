# -*- coding: utf-8 -*-
"""Grava um video da tela "Visao geral e dashboards" (8543, iagenticshmg) passando por todas as abas.
So leitura no Desk. Tambem baixa o PDF do report gerado pela tela real.
uso: python video.py <pasta_saida>"""
import sys, os, json, glob, base64, hmac, hashlib, time, shutil
from playwright.sync_api import sync_playwright

DESK = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills"
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "video"))
EMAIL, NOME = "marcos.farinha@iagenticsbr.com", "Marcos Farinha"
TABS = [("geral", "Vis\u00e3o geral"), ("uso", "Uso"), ("saving", "Saving"), ("neg", "Negocia\u00e7\u00f5es e SLA"),
        ("est", "Estrat\u00e9gico"), ("hrfq", "Hist\u00f3rico de RFQs"), ("hrc", "Hist\u00f3rico de RCs"), ("hsp", "Hist\u00f3rico de Spend")]

bk = sorted(glob.glob(os.path.join(DESK, "backups_desk", "iagenticshmg-*")))[-1]
m8533 = json.loads(json.load(open(glob.glob(os.path.join(bk, "maestros", "8533-*"))[0], encoding="utf-8"))["TMaestro"]["Fluxo"])
SECRET = str({c["key"]: c["value"] for c in m8533["constants"]}["CST_NX_SECRET"])
m8543 = json.load(open(os.path.join(AQUI, "live", "8543_original.json"), encoding="utf-8"))["TMaestro"]
URL = m8543.get("TokenGet") or (m8543["Token"] + "&get=true")


def sign(ttl=3600):
    part = base64.urlsafe_b64encode(json.dumps({"e": EMAIL, "n": NOME, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


INIT = "window.NX_CTX=" + json.dumps({"nome": NOME, "email": EMAIL, "op": "4", "perfis": ["master"], "ctx": sign()}) + ";"
# legenda no canto, so no video (nao muda a tela)
LEG = """(t)=>{let d=document.getElementById('__leg');if(!d){d=document.createElement('div');d.id='__leg';
d.style.cssText='position:fixed;right:18px;bottom:18px;z-index:99;background:#060E28;color:#fff;font:600 15px system-ui;padding:9px 14px;border-radius:10px;opacity:.88';
document.body.appendChild(d);}d.textContent=t;}"""

os.makedirs(SAIDA, exist_ok=True)
tmp = os.path.join(SAIDA, "_tmp")
shutil.rmtree(tmp, ignore_errors=True)
logs = []
with sync_playwright() as p:
    try:
        b = p.chromium.launch(channel="chrome", headless=True)
    except Exception:
        b = p.chromium.launch(channel="msedge", headless=True)
    ctx = b.new_context(viewport={"width": 1366, "height": 768}, record_video_dir=tmp, record_video_size={"width": 1366, "height": 768}, accept_downloads=True)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: logs.append("[pageerror] %s" % str(e)[:200]))
    pg.add_init_script(INIT)
    pg.goto(URL, timeout=90000)
    pg.wait_for_selector('[role=tab][data-tab="geral"]', timeout=60000)
    pg.wait_for_function("document.querySelectorAll('#kp .k2').length===8", timeout=90000)
    pg.wait_for_timeout(2500)

    def rolar():
        alt = pg.evaluate("document.documentElement.scrollHeight") - 768
        pos = 0
        while pos < alt:
            pos += 170
            pg.mouse.wheel(0, 170)
            pg.wait_for_timeout(260)
        pg.wait_for_timeout(1200)
        pg.evaluate("window.scrollTo({top:0,behavior:'smooth'})")
        pg.wait_for_timeout(1300)

    for i, (t, nome) in enumerate(TABS):
        pg.evaluate(LEG, "%d/%d  %s" % (i + 1, len(TABS), nome))
        if i:
            pg.click('[role=tab][data-tab="%s"]' % t)
            pg.wait_for_timeout(1500)
            if t.startswith("h"):
                pg.wait_for_timeout(5000)  # historicos carregam ao abrir
        else:
            pg.wait_for_timeout(1500)
            pg.mouse.move(1180, 141)
            pg.wait_for_timeout(600)
        rolar()
        if t == "geral":
            pg.evaluate(LEG, "Baixar report da reuni\u00e3o (PDF)")
            with pg.expect_download(timeout=60000) as dl:
                pg.click("#btnrep")
            pg.wait_for_timeout(2000)
            dl.value.save_as(os.path.join(SAIDA, "report-reuniao_real.pdf"))
            logs.append("[download] " + dl.value.suggested_filename)
    pg.click('[role=tab][data-tab="geral"]')
    pg.evaluate(LEG, "Vis\u00e3o geral")
    pg.wait_for_timeout(2500)
    vid = pg.video.path()
    ctx.close()
    b.close()
dest = os.path.join(SAIDA, "painel-gestor_visao-geral.webm")
shutil.move(vid, dest)
shutil.rmtree(tmp, ignore_errors=True)
print("video:", dest, os.path.getsize(dest) // 1024, "KB")
print("\n".join(logs) or "sem erros JS")
