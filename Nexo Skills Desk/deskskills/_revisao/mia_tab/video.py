# -*- coding: utf-8 -*-
"""IAG-322: video + prints do Tab na casca real do NEXO hmg (ja publicada). So digita no campo, nao envia nada.
Uma rodada, navegador fecha sempre. Saida em midia/. Log em _vid.txt."""
import os, ssl, shutil, subprocess, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
log = open(os.path.join(AQUI, "_vid.txt"), "w", encoding="utf-8")
def p(*a):
    print(*a, file=log, flush=True)
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
HTML = open(os.path.join(AQUI, "casca.html"), encoding="utf-8").read()
assert "IAG-322-TAB" in HTML, "casca.html ainda e a versao antiga; rode casca.py"
CTX = ssl.create_default_context()
OUT = os.path.join(AQUI, "midia")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
LEG = """(t)=>{let d=document.getElementById('__leg');if(!d){d=document.createElement('div');d.id='__leg';
d.style.cssText='position:fixed;left:50%;transform:translateX(-50%);top:14px;z-index:2147483647;background:#060E28;color:#fff;font:600 15px system-ui;padding:9px 14px;border-radius:10px;opacity:.92';
document.body.appendChild(d);}d.textContent=t;}"""


def handler(route, req):
    if req.url.split("?")[0].rstrip("/") == HOST + "/__casca":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML)
    try:
        r = urllib.request.Request(req.url, data=req.post_data_buffer, method=req.method, headers={k: v for k, v in req.headers.items() if k.lower() in ("content-type", "authorization")})
        with urllib.request.urlopen(r, context=CTX, timeout=60) as x:
            body, st, ct = x.read(), x.status, x.headers.get("Content-Type", "text/html")
    except urllib.error.HTTPError as e:
        body, st, ct = e.read(), e.code, e.headers.get("Content-Type", "text/plain")
    except Exception as e:
        body, st, ct = str(e).encode(), 599, "text/plain"
    route.fulfill(status=st, body=body, headers={"content-type": ct, "access-control-allow-origin": "*"})


erros = []
vid = None
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    try:
        cx = b.new_context(viewport={"width": 1366, "height": 768}, record_video_dir=os.path.join(OUT, "_tmp"), record_video_size={"width": 1366, "height": 768})
        pg = cx.new_page()
        pg.set_default_timeout(8000)
        pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
        pg.route(HOST + "/**", handler)
        pg.goto(HOST + "/__casca", timeout=60000)
        pg.wait_for_selector("#mi", timeout=60000)
        pg.wait_for_timeout(3000)

        def passo(inp, legenda, digitar, teclas, shot, limpar=True):
            pg.evaluate(LEG, legenda)
            if limpar:
                pg.fill("#" + inp, "")
            pg.focus("#" + inp)
            pg.keyboard.type(digitar, delay=130)
            pg.wait_for_timeout(900)
            for k in teclas:
                pg.keyboard.press(k)
                pg.wait_for_timeout(700)
            pg.wait_for_timeout(1200)
            p("==", legenda, "->", repr(pg.input_value("#" + inp)))
            if shot:
                pg.screenshot(path=os.path.join(OUT, shot))

        passo("mi", "Digite /sp e aperte Tab", "/sp", [], None)
        passo("mi", "Tab completa o comando, sem enviar", "", ["Tab"], "print 1 sp + tab completa spend.png", limpar=False)
        passo("mi", "Continue digitando e aperte Tab: completa a variacao", "ar", ["Tab"], "print 2 spend ar + tab completa variacao.png", limpar=False)
        passo("mi", "Com as setas, o Tab usa o comando marcado", "/", ["ArrowDown", "ArrowDown", "Tab"], "print 3 setas + tab.png")
        passo("mi", "Menu fechado: Tab segue normal (vai para o botao)", "oi", ["Tab"], "print 4 menu fechado tab normal.png")
        pg.fill("#mi", "")
        pg.evaluate("()=>{var r=telasVisiveis().filter(function(x){return x.id!=='home'&&x.id!=='rc'});ir(r[0].id)}")
        pg.wait_for_timeout(1200)
        if pg.is_visible("#mfab"):
            pg.click("#mfab")
        else:
            pg.evaluate("()=>popAbrir()")
        pg.wait_for_timeout(1000)
        passo("mpi", "No chat flutuante funciona igual", "/sp", ["Tab"], "print 5 chat flutuante.png")
        pg.wait_for_timeout(1500)
        vid = pg.video.path()
        cx.close()
    except Exception as ex:
        p("ERRO", str(ex)[:300])
    finally:
        b.close()
if vid:
    import imageio_ffmpeg
    mp4 = os.path.join(OUT, "video.mp4")
    r = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", vid, "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], capture_output=True, text=True)
    shutil.rmtree(os.path.join(OUT, "_tmp"), ignore_errors=True)
    p("ffmpeg", r.returncode, os.path.getsize(mp4) // 1024, "KB")
p("erros JS:", erros or "nenhum")
p("FIM")
