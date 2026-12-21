# -*- coding: utf-8 -*-
"""IAG-321 filtros do /spend: video + prints na casca real do NEXO hmg (operador 13). So leitura:
/spend e os cartoes so consultam. Saida em midia2/. Log em _vid2.txt."""
import os, ssl, shutil, subprocess, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
log = open(os.path.join(AQUI, "_vid2.txt"), "w", encoding="utf-8")
def p(*a):
    print(*a, file=log, flush=True)
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
HTML = open(os.path.join(AQUI, "casca.html"), encoding="utf-8").read()
CTX = ssl.create_default_context()
OUT = os.path.join(AQUI, "midia2")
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

    def n_msgs():
        return pg.evaluate("()=>document.querySelectorAll('#chat .msg.m').length")

    def esperar(n0, txt):
        try:
            pg.wait_for_function("""([n,t])=>{const m=document.querySelectorAll('#chat .msg.m');if(m.length<=n)return false;
              const u=m[m.length-1];return !u.querySelector('.dots') && u.innerText.indexOf(t)>-1}""", arg=[n0, txt], timeout=150000)
        except Exception as e:
            p("sem resposta com", txt, str(e)[:100])
        pg.wait_for_timeout(2000)
        pg.evaluate("()=>{const m=document.querySelectorAll('#chat .msg');const u=m[m.length-1];if(u)u.scrollIntoView({block:'start',behavior:'smooth'})}")
        pg.wait_for_timeout(2200)
        ult = pg.evaluate("()=>{const m=document.querySelectorAll('#chat .msg.m');return m.length?m[m.length-1].innerText:''}")
        p("   ->", ult.replace("\n", " | ")[:400])

    def digitar(texto, legenda, shot, txt):
        pg.evaluate(LEG, legenda)
        n0 = n_msgs()
        pg.click("#mi")
        pg.keyboard.type(texto, delay=90)
        pg.wait_for_timeout(700)
        if pg.is_visible("#cmdm"):
            pg.keyboard.press("Escape")
        pg.press("#mi", "Enter")
        p("==", texto)
        esperar(n0, txt)
        pg.screenshot(path=os.path.join(OUT, shot))

    def clicar(titulo, legenda, shot, txt, idx=None):
        pg.evaluate(LEG, legenda)
        n0 = n_msgs()
        cards = pg.locator("#chat .msg.m").last.locator("button.icard[data-act='ask']")
        alvo = cards.nth(idx) if idx is not None else cards.filter(has_text=titulo).first
        p("== clique", titulo or ("cartao %d" % idx), "->", alvo.get_attribute("data-s"))
        alvo.scroll_into_view_if_needed()
        pg.wait_for_timeout(800)
        alvo.hover()
        pg.wait_for_timeout(600)
        alvo.click()
        esperar(n0, txt)
        pg.screenshot(path=os.path.join(OUT, shot))

    digitar("/spend", "/spend sozinho mostra os filtros", "print 1 spend menu de filtros.png", "escolha como quer filtrar")
    clicar("Por área", "Por área: centros de custo com o total", "print 2 spend lista de areas.png", "Spend por área")
    clicar("", "Clique numa área: spend só daquele centro de custo", "print 3 spend area escolhida.png", "área:", idx=0)
    digitar("/spend ti", "/spend ti traz a área / categoria TI", "print 4 spend ti.png", "Spend no seu escopo")
    digitar("/spend categoria", "/spend categoria: categorias com o total", "print 5 spend lista de categorias.png", "Spend por categoria")
    clicar("", "Clique numa categoria: spend só dela", "print 6 spend categoria escolhida.png", "categoria:", idx=0)
    digitar("/spend usuario", "/spend usuario: solicitantes com o total", "print 7 spend lista de solicitantes.png", "Spend por solicitante")
    digitar("/spend periodo", "/spend periodo: atalhos de período", "print 8 spend periodos.png", "Spend por período")
    clicar("Últimos 30 dias", "Clique no período", "print 9 spend 30 dias.png", "últimos 30 dia")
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
