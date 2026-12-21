# -*- coding: utf-8 -*-
"""IAG-322: testa o Tab na casca real do NEXO hmg, com o patch aplicado SO no navegador (nada e publicado).
Uso: teste_previa.py [--publicado]  (sem argumento: casca + patch; com --publicado: casca como esta no Desk).
So digita no campo; o unico envio e um /spend 30d (consulta) para provar que o Enter continua enviando.
Log em _previa.txt, prints em previa/."""
import os, sys, ssl, shutil, urllib.request, urllib.error
from playwright.sync_api import sync_playwright
import patch
AQUI = os.path.dirname(os.path.abspath(__file__))
PUB = "--publicado" in sys.argv
SO_FLUT = "--so-flutuante" in sys.argv
log = open(os.path.join(AQUI, "_previa%s.txt" % ("_pub" if PUB else "")), "w", encoding="utf-8")
def p(*a):
    print(*a, file=log, flush=True)
HOST = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws"
HTML = open(os.path.join(AQUI, "casca.html"), encoding="utf-8").read()
if not PUB:
    HTML = patch.aplicar(HTML)
CTX = ssl.create_default_context()
OUT = os.path.join(AQUI, "previa_pub" if PUB else "previa")
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT)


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


falhas, erros = [], []
def ok(cond, nome, extra=""):
    p(("OK   " if cond else "FALHA"), nome, extra)
    if not cond:
        falhas.append(nome)

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 1366, "height": 768})
    pg.on("pageerror", lambda e: erros.append(str(e)[:200]))
    pg.route(HOST + "/**", handler)
    pg.set_default_timeout(8000)
    pg.goto(HOST + "/__casca", timeout=60000)
    pg.wait_for_selector("#mi", timeout=60000)
    pg.wait_for_timeout(2500)

    def estado(inp, menu):
        return pg.evaluate("""([i,m])=>({v:document.getElementById(i).value, foco:(document.activeElement||{}).id||'',
          aberto:!document.getElementById(m).hidden, det:document.getElementById(m).classList.contains('det'),
          msgs:document.querySelectorAll('.msg').length,
          marcado:((document.querySelector('#'+m+' .cmdi[aria-selected="true"] b')||{}).textContent||''),
          dica:((document.querySelector('#'+m+' .cd > .dica:last-child')||{}).textContent||'')})""", [inp, menu])

    def bateria(inp, menu, tag):
        def limpa():
            pg.fill("#" + inp, "")
            pg.focus("#" + inp)
            pg.fill("#" + inp, "")
            pg.wait_for_timeout(200)
        limpa()
        pg.keyboard.type("/sp", delay=60); pg.wait_for_timeout(300)
        e0 = estado(inp, menu)
        pg.keyboard.press("Tab"); pg.wait_for_timeout(400)
        e1 = estado(inp, menu)
        p(tag, "/sp + Tab:", e1)
        ok(e1["v"] == "/spend ", tag + " /sp + Tab vira '/spend '", repr(e1["v"]))
        ok(e1["foco"] == inp, tag + " foco continua no campo")
        ok(e1["msgs"] == e0["msgs"], tag + " Tab nao envia")
        ok(e1["aberto"] and e1["det"], tag + " menu mostra o detalhe do /spend")
        pg.screenshot(path=os.path.join(OUT, "%s 1 sp + tab.png" % tag))
        pg.keyboard.type("a", delay=60); pg.wait_for_timeout(300)
        pg.keyboard.press("Tab"); pg.wait_for_timeout(400)
        e2 = estado(inp, menu)
        ok(e2["v"] == "/spend ano", tag + " '/spend a' + Tab completa a 1a variacao com 'a'", repr(e2["v"]))
        pg.fill("#" + inp, ""); pg.keyboard.type("/spend ar", delay=60); pg.wait_for_timeout(300)
        pg.keyboard.press("Tab"); pg.wait_for_timeout(400)
        e2 = estado(inp, menu)
        ok(e2["v"] == "/spend area TI 30d", tag + " '/spend ar' + Tab completa a variacao de area", repr(e2["v"]))
        pg.screenshot(path=os.path.join(OUT, "%s 2 spend a + tab.png" % tag))
        limpa()
        pg.keyboard.type("/", delay=60); pg.wait_for_timeout(300)
        pg.keyboard.press("ArrowDown"); pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(300)
        e3 = estado(inp, menu)
        pg.keyboard.press("Tab"); pg.wait_for_timeout(400)
        e4 = estado(inp, menu)
        ok(e4["v"].strip() == e3["marcado"] and e4["v"] != "/", tag + " setas + Tab usa o comando marcado", "%r -> %r" % (e3["marcado"], e4["v"]))
        limpa()
        pg.keyboard.type("/rc R", delay=60); pg.wait_for_timeout(300)
        pg.keyboard.press("Tab"); pg.wait_for_timeout(400)
        e5 = estado(inp, menu)
        ok(e5["v"] == "/rc RC-", tag + " variacao com reticencias para antes do '\u2026'", repr(e5["v"]))
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        e6 = estado(inp, menu)
        ok(not e6["aberto"], tag + " Esc fecha o menu")
        pg.keyboard.press("Tab"); pg.wait_for_timeout(300)
        e7 = estado(inp, menu)
        ok(e7["foco"] != inp, tag + " menu fechado: Tab sai do campo", "foco=" + e7["foco"])
        limpa()
        pg.keyboard.type("oi", delay=60)
        pg.keyboard.press("Tab"); pg.wait_for_timeout(300)
        e8 = estado(inp, menu)
        ok(e8["foco"] != inp and e8["v"] == "oi", tag + " texto sem '/': Tab normal")
        limpa()
        pg.keyboard.type("/sp", delay=60); pg.wait_for_timeout(300)
        pg.keyboard.press("Shift+Tab"); pg.wait_for_timeout(300)
        e9 = estado(inp, menu)
        ok(e9["foco"] != inp and e9["v"] == "/sp", tag + " Shift+Tab normal")
        return e1

    try:
        if not SO_FLUT:
            e = bateria("mi", "cmdm", "inicio")
            ok("Tab" in e["dica"], "inicio dica fala do Tab", repr(e["dica"]))
            # Enter continua enviando
            pg.fill("#mi", ""); pg.click("#mi")
            pg.keyboard.type("/spend 30d", delay=40); pg.wait_for_timeout(300)
            n0 = estado("mi", "cmdm")["msgs"]
            pg.keyboard.press("Enter"); pg.wait_for_timeout(1500)
            ok(estado("mi", "cmdm")["msgs"] > n0, "inicio Enter envia")
            pg.wait_for_timeout(1000)
            # ajuda do /spend no menu
            pg.fill("#mi", ""); pg.click("#mi"); pg.keyboard.type("/spend ", delay=40); pg.wait_for_timeout(400)
            txt = pg.inner_text("#cmdm")
            ok(("/spend area TI 30d" in txt) == (not PUB), "ajuda do /spend com area/categoria", "")
            pg.screenshot(path=os.path.join(OUT, "inicio 3 ajuda do spend.png"))
            pg.fill("#mi", "")
        # chat flutuante: vai para outra tela e abre o popup
        pg.evaluate("()=>{var r=telasVisiveis().filter(function(x){return x.id!=='home'&&x.id!=='rc'});ir(r[0].id)}")
        pg.wait_for_timeout(1200)
        if pg.is_visible("#mfab"):
            pg.click("#mfab")
        else:
            pg.evaluate("()=>popAbrir()")
        pg.wait_for_timeout(800)
        p("popup:", pg.evaluate("()=>({cur:cur, pop:document.getElementById('mpop').hidden, mpi:!!document.getElementById('mpi').offsetParent})"))
        bateria("mpi", "mpcmd", "flutuante")
    except Exception as ex:
        falhas.append("erro no teste: " + str(ex)[:150])
    finally:
        b.close()
ok(not erros, "sem erro de JS", str(erros[:3]))
p("RESUMO:", "%d falha(s)" % len(falhas), falhas)
p("FIM")
