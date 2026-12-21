# -*- coding: utf-8 -*-
"""Renderiza um PDF em PNG (uma imagem por pagina) usando pdf.js no Chrome. Mostra o texto de cada pagina.
uso: python render_pdf.py <arquivo.pdf> [prefixo_saida]"""
import sys, os, base64, json
from playwright.sync_api import sync_playwright

PDFJS = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"
WORKER = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js"


def render(pdf, prefixo):
    b64 = base64.b64encode(open(pdf, "rb").read()).decode()
    html = "<html><body style='margin:0;background:#888'><div id=o></div><script src='%s'></script></body></html>" % PDFJS
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="chrome", headless=True)
        except Exception:
            b = p.chromium.launch(channel="msedge", headless=True)
        pg = b.new_page(viewport={"width": 1000, "height": 1300})
        pg.route("https://render.local/", lambda r, q: r.fulfill(status=200, body=html, headers={"content-type": "text/html"}))
        pg.goto("https://render.local/")
        pg.wait_for_function("window.pdfjsLib")
        res = pg.evaluate("""async ([b64, worker]) => {
          pdfjsLib.GlobalWorkerOptions.workerSrc = worker;
          const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
          const doc = await pdfjsLib.getDocument({data: bin}).promise;
          const out = [];
          for (let i = 1; i <= doc.numPages; i++) {
            const page = await doc.getPage(i);
            const vp = page.getViewport({scale: 1.6});
            const c = document.createElement('canvas'); c.width = vp.width; c.height = vp.height; c.id = 'p' + i;
            c.style.display = 'block'; c.style.marginBottom = '10px';
            document.getElementById('o').appendChild(c);
            await page.render({canvasContext: c.getContext('2d'), viewport: vp}).promise;
            const tc = await page.getTextContent();
            out.push(tc.items.map(t => t.str).join(' '));
          }
          return out;
        }""", [b64, WORKER])
        print("PDF com %d pagina(s)" % len(res))
        for i, t in enumerate(res, 1):
            pg.locator("#p%d" % i).screenshot(path="%s_p%d.png" % (prefixo, i))
            print("  p%d: %s" % (i, t[:700]))
        b.close()
    return len(res)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(sys.argv[1])[0])
