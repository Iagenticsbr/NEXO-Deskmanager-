# -*- coding: utf-8 -*-
"""R44 / IAG-307 - confere as telas SERVIDAS no hmg (o que o navegador recebe), so leitura:
8545 (frame minhas) e 8531 (frame rfq) por GET; casca 8533 por POST como o Space faz (operador_cod do master).
Para cada uma: marcador do IAG-307 presente e node --check em todos os <script> inline."""
import base64, json, os, re, subprocess, sys, time
import requests
from _nx import Nexo
from _env import OUT

N = Nexo("hmg")
RES = []


def ok(nome, cond, det=""):
    RES.append((nome, bool(cond)))
    print(("[PASS] " if cond else "[FAIL] ") + nome + ((" -> " + str(det)[:200]) if det else ""))


def html_de(txt):
    t = (txt or "").strip()
    if t.startswith("{"):
        try:
            j = json.loads(t)
            for k in ("BASE64", "base64", "form_base64"):
                if j.get(k):
                    return base64.b64decode(j[k]).decode("utf-8", "replace"), j
        except Exception:
            pass
    return t, None


def node(html, tag):
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)
    ruins = []
    for i, js in enumerate(scripts):
        fn = os.path.join(OUT, "_srv_%s_%d.js" % (tag, i))
        open(fn, "w", encoding="utf-8").write(js)
        r = subprocess.run(["node", "--check", fn], capture_output=True, text=True)
        if r.returncode:
            ruins.append((i, r.stderr[:300]))
        else:
            os.remove(fn)
    return len(scripts), ruins


for frame, marca, tag in (("minhas", "IAG-307-PARECER", "8545"), ("rfq", "IAG-307-PARECER-DOSSIE", "8531")):
    t = requests.get(N.frames[frame] + "&_v=%d" % time.time(), timeout=120).text
    h, _ = html_de(t)
    n, ruins = node(h, tag)
    ok("%s servido tem o IAG-307" % tag, marca in h, len(h))
    ok("%s servido: %d scripts passam no node --check" % (tag, n), not ruins, ruins)

d, fl = N.A.pull("8533")
url = str(d["TMaestro"]["Token"]).replace("&get=true", "")  # o campo Token ja e a URL completa do webhook
op = None
ops = N.A.post("/Operadores/lista", {"Pesquisa": N.master, "Ativo": "S", "Colunas": {"Chave": "on", "Email": "on"}, "Ordem": []})
for x in ops.get("root") or []:
    if str(x.get("Email", "")).strip().lower() == N.master:
        op = str(x.get("Chave"))
r = requests.post(url, json={"operador_cod": op}, timeout=170)
h, j = html_de(r.text)
casca = ""
if j and j.get("form_base64"):
    casca = h
nx = {}
try:
    b64nx = (j or {}).get("nx_b64") or ""
    if not b64nx:
        m = re.search(r'data-nx="([A-Za-z0-9+/=]+)"', h)
        b64nx = m.group(1) if m else "e30="
    nx = json.loads(base64.b64decode(b64nx).decode())
except Exception:
    pass
alvo = casca or h
n, ruins = node(alvo, "8533")
ok("casca servida tem o item Parecer tecnico no MENU", "{id:'parecer'" in alvo, len(alvo))
ok("casca servida: %d scripts passam no node --check" % n, not ruins, ruins)
ok("build_nx libera o frame 'minhas' (usado pelo item)", "minhas" in (nx.get("frames") or {}), sorted((nx.get("frames") or {}).keys()))
falhas = [x for x, c in RES if not c]
print("\n%d/%d PASS" % (len(RES) - len(falhas), len(RES)))
sys.exit(1 if falhas else 0)
