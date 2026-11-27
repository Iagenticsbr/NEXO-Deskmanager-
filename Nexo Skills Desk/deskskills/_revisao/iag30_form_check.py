"""node --check de todos os <script> do template novo do form (IAG-30)."""
import re, os, subprocess
html = open("live/8238_form_template_new.html", encoding="utf-8").read()
scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)
assert scripts, "nenhum script encontrado"
ok = True
for i, js in enumerate(scripts):
    js2 = re.sub(r"__[A-Z_]+__", "null", js)
    fn = "_chk_form_%d.js" % i
    open(fn, "w", encoding="utf-8").write(js2)
    r = subprocess.run(["node", "--check", fn], capture_output=True, text=True)
    if r.returncode == 0:
        os.remove(fn)
        print("script %d OK (%d bytes)" % (i, len(js)))
    else:
        ok = False
        print("script %d FALHOU: %s" % (i, r.stderr[:500]))
print("TODOS OK" if ok else "FALHAS")
