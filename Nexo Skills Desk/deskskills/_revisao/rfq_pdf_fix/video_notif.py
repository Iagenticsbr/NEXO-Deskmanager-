# -*- coding: utf-8 -*-
"""IAG-313: video curto do botao "Notificar vencedores e perdedores" no cartao da OC, com a pagina PUBLICADA
(live4/pagina_publicada.html) e uma RFQ real com OC. So leitura: o proxy do teste_pdf bloqueia NotificarResultado
(nenhum e-mail sai). Saida midia_notif/."""
import os, sys, json, shutil, subprocess
AQUI = os.path.dirname(os.path.abspath(__file__))
RFQ = sys.argv[1] if len(sys.argv) > 1 else "RFQ-D67D8B41BC1AB6F9-01"
OUT = os.path.join(AQUI, "midia_notif")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
sys.argv = [sys.argv[0], os.path.join(AQUI, "live4", "pagina_publicada.html"), OUT]
src = open(os.path.join(AQUI, "teste_pdf.py"), encoding="utf-8").read().split("with sync_playwright() as p:")[0]
g = {"__file__": os.path.join(AQUI, "teste_pdf.py"), "__name__": "x"}
exec(src, g)
from playwright.sync_api import sync_playwright
LEG = """(t)=>{let d=document.getElementById('__leg');if(!d){d=document.createElement('div');d.id='__leg';
d.style.cssText='position:fixed;left:50%;transform:translateX(-50%);top:14px;z-index:2147483647;background:#060E28;color:#fff;font:600 15px system-ui;padding:9px 14px;border-radius:10px;opacity:.92';
document.body.appendChild(d);}d.textContent=t;}"""
vid = None
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", headless=True)
    try:
        ctx = br.new_context(viewport={"width": 1366, "height": 768}, record_video_dir=os.path.join(OUT, "_tmp"), record_video_size={"width": 1366, "height": 768})
        pg = ctx.new_page()
        pg.set_default_timeout(20000)
        pg.on("pageerror", lambda e: g["log"].append("[pageerror] %s" % str(e)[:250]))
        pg.add_init_script(g["INIT"])
        pg.route("**/*.lambda-url.*/**", g["proxy"])
        pg.route("https://rfq.local/", lambda r, q: r.fulfill(status=200, body=g["html"], headers={"content-type": "text/html; charset=utf-8"}))
        pg.goto("https://rfq.local/")
        pg.wait_for_timeout(9000)
        pg.evaluate("r=>abrirDossie(r)", RFQ)
        pg.wait_for_function("typeof DOS!=='undefined'&&DOS&&DOS.rfq&&DOS.rfq.rfq===%s" % json.dumps(RFQ), timeout=60000)
        pg.wait_for_timeout(2000)
        pg.evaluate(LEG, "Seleção e OC com a OC já gerada")
        pg.evaluate("()=>{try{tab('oc')}catch(e){}}")
        pg.wait_for_timeout(2500)
        ok = pg.evaluate("()=>!!document.getElementById('nx_notif_oc')")
        print("botao:", ok)
        pg.evaluate("()=>{var e=document.getElementById('nx_notif_oc');if(e)e.scrollIntoView({block:'center',behavior:'smooth'})}")
        pg.wait_for_timeout(1500)
        pg.evaluate(LEG, "Novo: botão Notificar vencedores e perdedores no cartão da OC")
        if ok:
            pg.hover("#nx_notif_oc button")
        pg.wait_for_timeout(2500)
        pg.screenshot(path=os.path.join(OUT, "print botao notificar no cartao da OC.png"))
        pg.wait_for_timeout(1500)
        vid = pg.video.path()
        ctx.close()
    finally:
        br.close()
if vid:
    import imageio_ffmpeg
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", vid, "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(OUT, "video.mp4")], capture_output=True, text=True)
    shutil.rmtree(os.path.join(OUT, "_tmp"), ignore_errors=True)
    print("ffmpeg", r.returncode, os.path.getsize(os.path.join(OUT, "video.mp4")) // 1024, "KB")
print("\n".join(x for x in g["log"] if "pageerror" in x) or "sem erro de JS")
