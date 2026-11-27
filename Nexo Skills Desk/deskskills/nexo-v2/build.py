#!/usr/bin/env python3
"""NEXO v2 — build.

Junta CSS/JS/ícones compartilhados dentro de cada página e gera arquivos ÚNICOS em dist/,
prontos para colar num bloco PARSE de Maestro.

Diretivas aceitas nas páginas de src/pages/*.html:
  <!--@css tokens components-->     -> <style> com os arquivos de src/shared/*.css (minificados)
  <!--@js core-->                   -> <script> com src/shared/core.js
  <!--@icons-->                     -> sprite SVG de src/shared/icons.svg.html
  <!--DEV--> ... <!--/DEV-->        -> removido no build (mock/dev only)
  /*@MAESTRO:HTTP_X.RESPONSE_BODY*/ default /*@END*/  -> {{HTTP_X.RESPONSE_BODY}}   (interpolação do Maestro)

Verificações (falham o build): "{{" fora das diretivas, recurso externo não permitido,
tamanho acima do limite. Avisos: localStorage direto, tamanho perto do limite.

Uso:  python build.py            (todas as páginas)
      python build.py rfq form-rc
"""
import base64, glob, json, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
DIST = os.path.join(ROOT, "dist")
LIMIT_KB = 88          # limite padrão (HTML final)
WARN_KB = 70
# limites por página — o Fluxo inteiro do Maestro precisa caber (~150-190 KB em base64; 413 acima disso)
PAGE_LIMIT_KB = {"shell": 26, "form-rc": 70, "alcada": 56, "rfq": 84, "spend": 60, "config": 66, "fornecedor": 48, "torre": 26}
ALLOWED_HOSTS = ("fonts.googleapis.com", "fonts.gstatic.com")

def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

def min_css(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([{};,>])\s*", r"\1", s)
    s = re.sub(r":\s+", ":", s)
    s = s.replace(";}", "}")
    return s.strip()

def min_js(s):
    out = []
    in_block = False
    for line in s.splitlines():
        t = line.strip()
        if in_block:
            if "*/" in t:
                in_block = False
            continue
        if t.startswith("/*") and not t.startswith("/*@"):
            if "*/" not in t:
                in_block = True
            continue
        if not t or t.startswith("//"):
            continue
        out.append(t)
    return "\n".join(out)

def prune_css(css, scan):
    """remove regras cujo(s) .nx-* não aparecem em nenhum lugar da página (html/js). Conservador."""
    def keep(sel):
        for cls in re.findall(r"\.(nx-[\w-]+)", sel):
            if not re.search(r"(?<![\w-])" + re.escape(cls) + r"(?![\w-])", scan):
                return False
        return True
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j < 0:
            out.append(css[i:]); break
        head = css[i:j]
        depth, k = 1, j + 1
        while k < n and depth:
            depth += (css[k] == "{") - (css[k] == "}"); k += 1
        block = css[j + 1:k - 1]
        if head.strip().startswith("@media") or head.strip().startswith("@supports"):
            inner = prune_css(block, scan)
            if inner:
                out.append(head + "{" + inner + "}")
        elif head.strip().startswith("@"):
            out.append(head + "{" + block + "}")
        else:
            sels = [x for x in head.split(",") if keep(x)]
            if sels:
                out.append(",".join(sels) + "{" + block + "}")
        i = k
    return "".join(out)

def prune_icons(sprite, scan):
    used = set(re.findall(r"#i-([\w-]+)", scan)) | set(re.findall(r"icon\(\s*['\"]([\w-]+)['\"]", scan))
    used |= set(re.findall(r"i-([\w-]+)", scan))
    used |= {"check-circle", "alert", "file", "x"}          # usados por core.js (toast, empty, erro)
    def f(m):
        return m.group(0) if m.group(1) in used else ""
    return re.sub(r'<symbol id="i-([\w-]+)".*?</symbol>', f, sprite, flags=re.S)

DEV_MODE = False
MARKS = []
ESBUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools', 'node', 'node_modules', '.bin', 'esbuild.cmd' if os.name == 'nt' else 'esbuild')

def inline_shared(html, name):
    def css(m):
        parts = m.group(1).split()
        return "<style>" + "".join(min_css(read(os.path.join(SRC, "shared", p + ".css"))) for p in parts) + "</style>"
    def js(m):
        parts = m.group(1).split()
        return "<script>" + "\n".join(min_js(read(os.path.join(SRC, "shared", p + ".js"))) for p in parts) + "</script>"
    html = re.sub(r"<!--@js ([^>]+?)-->", js, html)
    scan = html                                   # página + JS compartilhado já inlined
    html = re.sub(r"<!--@css ([^>]+?)-->", lambda m: re.sub(r"<style>(.*?)</style>", lambda k: "<style>" + prune_css(k.group(1), scan) + "</style>", css(m), flags=re.S), html)
    sprite = re.sub(r">\s+<", "><", read(os.path.join(SRC, "shared", "icons.svg.html")).strip())
    html = html.replace("<!--@icons-->", prune_icons(sprite, scan))
    if DEV_MODE:
        html = html.replace("<!--DEV-->", "").replace("<!--/DEV-->", "")
    else:
        html = re.sub(r"<!--DEV-->.*?<!--/DEV-->", "", html, flags=re.S)
    if DEV_MODE:
        html = re.sub(r"/\*@MAESTRO:([\w.\-]+)\*/(.*?)/\*@END\*/", lambda m: m.group(2), html, flags=re.S)
    else:
        def mk(m):
            MARKS.append(m.group(1)); return "__NXMARK%d__" % (len(MARKS) - 1)
        html = re.sub(r"/\*@MAESTRO:([\w.\-]+)\*/.*?/\*@END\*/", mk, html, flags=re.S)
    # logo oficial IAgentics (PNG otimizado embutido): <!--@logo--> ou <!--@logo purple-->
    def logo(m):
        v = (m.group(1) or "gradient").strip()
        b = read(os.path.join(SRC, "brand", "logo-" + v + ".b64")).strip()
        return '<img class="nx-logo" alt="IAgentics" width="150" height="35" src="data:image/png;base64,' + b + '">'
    html = re.sub(r"<!--@logo([^>]*)-->", logo, html)
    return html

def esb(code, loader):
    import subprocess
    r = subprocess.run([ESBUILD, "--minify", "--loader=" + loader, "--charset=utf8", "--legal-comments=none"], input=code, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit("esbuild falhou (%s): %s" % (loader, r.stderr[:400]))
    return r.stdout.strip()

def minify_real(html):
    """minificação de verdade (esbuild) em <style>/<script> inline; não renomeia globais (script clássico)."""
    html = re.sub(r"<style>(.*?)</style>", lambda m: "<style>" + esb(m.group(1), "css") + "</style>", html, flags=re.S)
    html = re.sub(r"<script>(.*?)</script>", lambda m: "<script>" + esb(m.group(1), "js") + "</script>", html, flags=re.S)
    return html

def restore_marks(html):
    for i, expr in enumerate(MARKS):
        html = html.replace("__NXMARK%d__" % i, "{{" + expr + "}}")
    return html

def strip_inline_page_code(html):
    """minifica <style>/<script> próprios da página (fora dos já minificados)."""
    def st(m):
        return "<style>" + min_css(m.group(1)) + "</style>"
    def sc(m):
        return "<script>" + min_js(m.group(1)) + "</script>"
    html = re.sub(r"<style>(.*?)</style>", lambda m: st(m) if "\n" in m.group(1) else m.group(0), html, flags=re.S)
    html = re.sub(r"<script>(.*?)</script>", lambda m: sc(m) if "\n" in m.group(1) else m.group(0), html, flags=re.S)
    return html

def collapse_html(html):
    # remove comentários HTML e espaço entre tags apenas fora de <script>/<style>/<pre>/<textarea>
    keep = []
    def stash(m):
        keep.append(m.group(0)); return "\x00%d\x00" % (len(keep) - 1)
    h = re.sub(r"<(script|style|pre|textarea)\b.*?</\1>", stash, html, flags=re.S | re.I)
    h = re.sub(r"<!--(?!\[).*?-->", "", h, flags=re.S)
    h = re.sub(r"\n\s*\n+", "\n", h)
    h = re.sub(r"^[ \t]+", "", h, flags=re.M)
    h = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], h)
    return h.strip() + "\n"

def check(name, html):
    errs, warns = [], []
    body = re.sub(r"\{\{[\w.\-]+\}\}", "", html)  # interpolações legítimas
    if "{{" in body:
        i = body.index("{{")
        errs.append("'{{' literal encontrado (Maestro interpretaria): ..." + body[max(0, i - 40):i + 40].replace("\n", " ") + "...")
    for u in re.findall(r"""<(?:script|img|link|iframe)[^>]*?(?:src|href)=["'](https?://[^"']+)""", html):
        if not any(h in u for h in ALLOWED_HOSTS) and "__" not in u:
            errs.append("recurso externo não permitido: " + u[:90])
    if re.search(r"(?<!\w)localStorage(?!\s*\.getItem\('__)", re.sub(r"try\{[^}]*localStorage[^}]*\}", "", html)) and "NX.mem" not in html:
        warns.append("usa localStorage direto (quebra em iframe sandbox) — use NX.mem")
    kb = len(html.encode("utf-8")) / 1024
    lim = PAGE_LIMIT_KB.get(name, LIMIT_KB)
    if kb > lim:
        errs.append("tamanho %.1f KB > limite %d KB desta página" % (kb, lim))
    elif kb > lim * 0.9:
        warns.append("tamanho %.1f KB perto do limite (%d KB)" % (kb, lim))
    for tok in ("prompt(", "confirm(", "alert("):
        if re.search(r"(?<![\w.])" + re.escape(tok), html):
            warns.append("usa " + tok + ") nativo — prefira NX.confirm/NX.prompt/NX.toast")
    return errs, warns, kb

def main(only):
    global DIST, DEV_MODE
    if "--dev" in only:
        only.discard("--dev"); DEV_MODE = True; DIST = os.path.join(ROOT, "dist-dev")
    os.makedirs(DIST, exist_ok=True)
    pages = sorted(glob.glob(os.path.join(SRC, "pages", "*.html")))
    manifest, failed = {}, False
    for p in pages:
        name = os.path.splitext(os.path.basename(p))[0]
        if only and name not in only:
            continue
        del MARKS[:]
        html = inline_shared(read(p), name)
        html = strip_inline_page_code(html)
        if not DEV_MODE:
            html = minify_real(html)
            html = restore_marks(html)
        html = collapse_html(html)
        errs, warns, kb = check(name, html)
        if DEV_MODE:
            errs = [e for e in errs if "tamanho" not in e]
        enc = base64.b64encode(urllib.parse.quote(html, safe="").encode()).decode()
        with open(os.path.join(DIST, name + ".html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(html)
        manifest[name] = {"kb": round(kb, 1), "b64_urlenc_kb": round(len(enc) / 1024, 1)}
        status = "ERRO" if errs else ("aviso" if warns else "ok")
        print("[%s] %-14s %6.1f KB  (base64 do fluxo ~ %6.1f KB)" % (status, name, kb, len(enc) / 1024))
        for e in errs:
            print("      x " + e); failed = True
        for w in warns:
            print("      ! " + w)
        if name == "form-rc":
            try:
                sys.path.insert(0, os.path.join(ROOT, "tools"))
                from lzss import compress, decode_template
                b = compress(html)
                assert decode_template(b) == html
                with open(os.path.join(DIST, "form-rc.lzss.b64.txt"), "w") as f:
                    f.write(b)
                manifest[name]["lzss_b64_kb"] = round(len(b) / 1024, 1)
                print("      constante CST_FORM_TEMPLATE_LZSS: %.1f KB (round-trip OK)" % (len(b) / 1024))
            except Exception as ex:
                print("      ! LZSS falhou:", ex)
    with open(os.path.join(DIST, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main(set(sys.argv[1:]))
