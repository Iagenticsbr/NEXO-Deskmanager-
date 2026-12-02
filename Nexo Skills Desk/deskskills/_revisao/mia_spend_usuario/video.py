# -*- coding: utf-8 -*-
"""Video + prints da MIA (/spend por usuario) na casca real do Nexo hmg (operador 13). So leitura:
os comandos /spend e /ajuda so consultam. Converte para mp4. Log em _vid.txt."""
import os, ssl, json, shutil, subprocess, urllib.request, urllib.error, glob
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
log = open(os.path.join(AQUI, "_vid.txt"), "w", encoding="utf-8")
def p(*a):
    print(*a, file=log, flush=True)
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
HTML = open(os.path.join(AQUI, "casca.html"), encoding="utf-8").read()
CTX = ssl.create_default_context()
OUT = os.path.join(AQUI, "midia")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)
LEG = """(t)=>{let d=document.getElementById('__leg');if(!d){d=document.createElement('div');d.id='__leg';
d.style.cssText='position:fixed;right:18px;top:14px;z-index:2147483647;background:#060E28;color:#fff;font:600 15px system-ui;padding:9px 14px;border-radius:10px;opacity:.9';
document.body.appendChild(d);}d.textContent=t;}"""


def handler(route, req):
    if req.url.split("?")[0].rstrip("/") == HOST + "/__casca":
        return route.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML)
    try:
        r = urllib.request.Request(req.url, data=req.post_data_buffer, method=req.method, headers={k: v for k, v in req.headers.items() if k.lower() in ("content-type", "authorization")})
        with urllib.request.urlopen(r, context=CTX, timeout=180) as x:
            body, st, ct = x.read(), x.status, x.headers.get("Content-Type", "text/html")
    except urllib.error.HTTPError as e:
        body, st, ct = e.read(), e.code, e.headers.get("Content-Type", "text/plain")
    except Exception as e:
        body, st, ct = str(e).encode(), 599, "text/plain"
    route.fulfill(status=st, body=body, headers={"content-type": ct, "access-control-allow-origin": "*"})


erros = []
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    cx = b.new_context(viewport={"width": 1366, "height": 768}, record_video_dir=os.path.join(OUT, "_tmp"), record_video_size={"width": 1366, "height": 768})
    pg = cx.new_page()
    pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
    pg.route(HOST + "/**", handler)
    pg.goto(HOST + "/__casca", timeout=120000)
    pg.wait_for_selector("#mi", timeout=120000)
    pg.wait_for_timeout(9000)
    n0 = pg.eval_on_selector_all("#chat > *", "e=>e.length")

    def cmd(texto, legenda, shot, espera_txt):
        pg.evaluate(LEG, legenda)
        pg.click("#mi")
        pg.keyboard.type(texto, delay=90)
        pg.wait_for_timeout(700)
        pg.keyboard.press("Escape") if pg.is_visible("#cmdm") else None
        pg.press("#mi", "Enter")
        try:
            pg.wait_for_function("(t)=>document.querySelector('#chat') && document.querySelector('#chat').innerText.indexOf(t)>-1", arg=espera_txt, timeout=150000)
        except Exception as e:
            p("sem resposta para", texto, str(e)[:120])
        pg.wait_for_timeout(2500)
        # mostra o comeco da resposta (cabecalho com o filtro), nao o fim dos graficos
        pg.evaluate("""(t)=>{const c=document.querySelector('#chat');if(!c)return;
          const els=[...c.querySelectorAll('*')].filter(e=>e.children.length===0&&e.textContent.indexOf(t)>-1);
          const alvo=els.length?els[els.length-1]:null;if(alvo)alvo.scrollIntoView({block:'start',behavior:'smooth'});}""", espera_txt)
        pg.wait_for_timeout(2500)
        pg.mouse.wheel(0, -60)
        pg.wait_for_timeout(1200)
        last = pg.evaluate("()=>{const c=document.querySelector('#chat');return c?c.innerText.slice(-700):''}")
        p("==", texto, "\n", last.replace("\n", " | ")[-500:])
        pg.screenshot(path=os.path.join(OUT, shot))

    cmd("/spend rodrigo", "/spend rodrigo  \u2192  spend s\u00f3 das RCs do Rodrigo", "print spend rodrigo.png", "solicitante:")
    pg.wait_for_timeout(1500)
    cmd("/spend rodrigo 30d", "/spend rodrigo 30d  \u2192  usu\u00e1rio + per\u00edodo", "print spend rodrigo 30d.png", "\u00faltimos 30 dia")
    cmd("/spend fulano", "Usu\u00e1rio n\u00e3o encontrado: a MIA lista os solicitantes", "print spend usuario nao encontrado.png", "N\u00e3o encontrei o solicitante")
    cmd("/ajuda", "/ajuda mostra o novo filtro", "print ajuda.png", "/spend")
    pg.wait_for_timeout(2500)
    vid = pg.video.path()
    cx.close()
    b.close()
import imageio_ffmpeg
ff = imageio_ffmpeg.get_ffmpeg_exe()
mp4 = os.path.join(OUT, "video.mp4")
r = subprocess.run([ff, "-y", "-i", vid, "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], capture_output=True, text=True)
shutil.rmtree(os.path.join(OUT, "_tmp"), ignore_errors=True)
p("ffmpeg", r.returncode, os.path.getsize(mp4) // 1024, "KB | erros JS:", erros or "nenhum")
p("FIM")
