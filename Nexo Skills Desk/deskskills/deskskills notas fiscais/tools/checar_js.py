# -*- coding: utf-8 -*-
"""node --check em cada <script> da pagina."""
import os, re, subprocess, tempfile, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
html = open(os.path.join(R, "embeds", "pagina.html"), encoding="utf-8").read()
ok = True
for i, s in enumerate(re.findall(r"<script>(.*?)</script>", html, flags=re.S)):
    p = os.path.join(tempfile.gettempdir(), "nxs_%d.js" % i)
    open(p, "w", encoding="utf-8").write(s)
    r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
    print("script", i, "ok" if r.returncode == 0 else "ERRO\n" + r.stderr[:800])
    ok = ok and r.returncode == 0
    os.remove(p)
sys.exit(0 if ok else 1)
