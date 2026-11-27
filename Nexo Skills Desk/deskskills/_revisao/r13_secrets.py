# -*- coding: utf-8 -*-
"""R13 - exposicao de segredos (nao imprime valores): onde os segredos aparecem em disco e nas paginas servidas."""
import sys, os, re, json, base64, ssl, urllib.request
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
from _dm_conn import _E

d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SEG = {"NX_SECRET": C["CST_NX_SECRET"], "SESSION_SECRET": C["CST_SESSION_SECRET"],
       "DESK_OPERADOR_KEY": _E.get("DESKMANAGER_OPERADOR_KEY", ""), "DESK_AMBIENTE_KEY": _E.get("DESKMANAGER_AMBIENTE_KEY", ""), "TOKEN_API_ATUAL": tok}
SEG = {k: v for k, v in SEG.items() if v and len(v) > 12}
print("segredos monitorados:", {k: len(v) for k, v in SEG.items()})
ROOTS = [r"C:\Users\Bueno\Documents\deskskills", r"C:\Users\Bueno\Downloads\nexo-desk-proxima-fase"]
EXT = {".txt", ".json", ".py", ".html", ".md", ".js", ".env", ".csv", ".mjs", ""}
hits = {}
nfiles = 0
for root in ROOTS:
    for dp, dn, fn in os.walk(root):
        if "__pycache__" in dp:
            continue
        for n in fn:
            p = os.path.join(dp, n)
            ext = os.path.splitext(n)[1].lower()
            if ext not in EXT:
                continue
            try:
                if os.path.getsize(p) > 8_000_000:
                    continue
                s = open(p, "r", encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            nfiles += 1
            for k, v in SEG.items():
                if v in s:
                    top = os.path.relpath(p, root).split(os.sep)[0]
                    hits.setdefault(k, {}).setdefault(top, []).append(os.path.relpath(p, root))
print("arquivos de texto varridos:", nfiles)
for k, g in hits.items():
    tot = sum(len(v) for v in g.values())
    print("\n[%s] aparece em %d arquivo(s):" % (k, tot))
    for top, lst in g.items():
        print("   %-34s %4d arquivo(s) ex.: %s" % (top, len(lst), ", ".join(lst[:2])[:130]))
# arquivos com nome sugestivo
print("\n== arquivos com nome sensivel ==")
for root in ROOTS:
    for dp, dn, fn in os.walk(root):
        for n in fn:
            if re.search(r"secret|tok|\.env|credential|password|senha|key", n, re.I) and not n.endswith((".pyc",)):
                p = os.path.join(dp, n)
                print("  ", os.path.relpath(p, root), os.path.getsize(p), "bytes")
# paginas servidas (GET sem autenticacao): contem segredos?
sslc = ssl.create_default_context()
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())
print("\n== paginas servidas por GET (sem autenticacao) ==")
for k, u in FR.items():
    h = urllib.request.urlopen(urllib.request.Request(u + "&_v=2"), context=sslc, timeout=90).read().decode("utf-8", "replace")
    achou = [n for n, v in SEG.items() if v in h]
    padroes = []
    if re.search(r'"?(smtp)?(senha|password)"?\s*[:=]\s*"[^"]{6,}"', h, re.I):
        padroes.append("campo senha com valor")
    if re.search(r"nxk_[A-Za-z0-9]{10,}", h):
        padroes.append("segredo nxk_")
    print("  %-10s %4dKB segredos_exatos=%s padroes=%s" % (k, len(h) // 1024, achou, padroes))
# o que a casca recebe (nx_b64) - ctx e segredo?
shell = {b["name"]: b for b in f["config"]}["PARSE_External_MiniApp"]["jsonata"]
print("\ncasca (codigo) contem algum segredo exato:", [n for n, v in SEG.items() if v in shell])
form = C["CST_FORM_TEMPLATE_LZSS"]
print("TTL do ctx assinado (build_nx): 43200s (12h) | session_ttl do formulario:", C.get("CST_SESSION_TTL"))
