# -*- coding: utf-8 -*-
"""IAG-318 logo: video curto com a pagina PUBLICADA do 8531 (live2/pagina_publicada.html), so leitura
(mesmo proxy do teste_pdf: so Listar/Dossie/Parecer consultar passam). Abre o Dossie, clica em
"Baixar report (PDF)" e mostra as paginas do PDF ja renderizadas em teste_live/. Saida midia_logo/video.mp4."""
import os, sys, shutil, subprocess, base64
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], os.path.join(AQUI, "live4", "pagina_publicada.html"), os.path.join(AQUI, "teste_fix")]
src = open(os.path.join(AQUI, "teste_pdf.py"), encoding="utf-8").read().split("with sync_playwright() as p:")[0]
g = {"__file__": os.path.join(AQUI, "teste_pdf.py"), "__name__": "x"}
exec(src, g)
from playwright.sync_api import sync_playwright
OUT = os.path.join(AQUI, "midia_fix")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
RFQ = "RFQ-D67D8B41BC1AB6F9-01"
imgs = "".join('<img src="data:image/png;base64,%s" style="display:block;margin:18px auto;width:760px;box-shadow:0 4px 18px rgba(6,14,40,.18)">'
               % base64.b64encode(open(os.path.join(AQUI, "teste_fix", f), "rb").read()).decode()
               for f in ("report_live-rodada2_p1.png", "report_live-rodada2_p2.png"))
VER = "<html><body style='margin:0;background:#525659;font-family:system-ui'>%s</body></html>" % imgs
LEG = """(t)=>{let d=document.getElementById('__leg');if(!d){d=document.createElement('div');d.id='__leg';
d.style.cssText='position:fixed;left:50%;transform:translateX(-50%);top:14px;z-index:2147483647;background:#060E28;color:#fff;font:600 15px system-ui;padding:9px 14px;border-radius:10px;opacity:.92';
document.body.appendChild(d);}d.textContent=t;}"""
vid = None
with sync_playwright() as p:
    br = p.chromium.launch(channel="chrome", headless=True)
    try:
        ctx = br.new_context(viewport={"width": 1366, "height": 768}, accept_downloads=True,
                             record_video_dir=os.path.join(OUT, "_tmp"), record_video_size={"width": 1366, "height": 768})
        pg = ctx.new_page()
        pg.set_default_timeout(15000)
        pg.add_init_script(g["INIT"])
        pg.route("**/*.lambda-url.*/**", g["proxy"])
        pg.route("https://rfq.local/", lambda r, q: r.fulfill(status=200, body=g["html"], headers={"content-type": "text/html; charset=utf-8"}))
        pg.route("https://rfq.local/pdf", lambda r, q: r.fulfill(status=200, body=VER, headers={"content-type": "text/html; charset=utf-8"}))
        pg.goto("https://rfq.local/")
        pg.wait_for_timeout(9000)
        pg.evaluate(LEG, "Dossiê da cotação: botão Baixar report (PDF)")
        pg.evaluate("r=>abrirDossie(r)", RFQ)
        pg.wait_for_function("typeof DOS!=='undefined'&&DOS&&DOS.rfq&&DOS.rfq.rfq===%r" % RFQ, timeout=90000)
        pg.wait_for_timeout(2000)
        pg.evaluate(LEG, "Dossiê da cotação: botão Baixar report (PDF)")
        pg.hover("#rep_rfq_btn")
        pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(OUT, "print 1 botao no dossie.png"))
        with pg.expect_download(timeout=90000) as dl:
            pg.click("#rep_rfq_btn")
        dl.value.save_as(os.path.join(OUT, "report-exemplo.pdf"))
        pg.wait_for_timeout(1200)
        pg.goto("https://rfq.local/pdf")
        pg.evaluate(LEG, "PDF da cotação de teste (2 rodadas): vencedora pela OC, saving e parecer da Rodada 1")
        pg.wait_for_timeout(3500)
        pg.screenshot(path=os.path.join(OUT, "print 2 pdf corrigido.png"))
        for _ in range(6):
            pg.mouse.wheel(0, 260)
            pg.wait_for_timeout(700)
        pg.evaluate(LEG, "Tabela de rodadas sem quebra de palavra")
        pg.wait_for_timeout(2500)
        vid = pg.video.path()
        ctx.close()
    finally:
        br.close()
if vid:
    import imageio_ffmpeg
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", vid, "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(OUT, "video.mp4")], capture_output=True, text=True)
    shutil.rmtree(os.path.join(OUT, "_tmp"), ignore_errors=True)
    print("ffmpeg", r.returncode, os.path.getsize(os.path.join(OUT, "video.mp4")) // 1024, "KB")
print("\n".join(x for x in g["log"] if "pageerror" in x or "console" in x) or "sem erro de JS")
