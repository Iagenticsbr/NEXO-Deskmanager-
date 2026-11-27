# -*- coding: utf-8 -*-
"""Sonda da plataforma para o DeskMail (Maestro proprio 'DeskMail - Sonda'; nao toca em nada do Nexo).
Descobre: como GET com query chega no BEGIN_init, quais formatos de resposta saem (html, gif, redirect),
se imaplib/smtplib/socket funcionam e o tempo de execucao."""
import os, sys, json, time, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dm import Amb, RAIZ, carregar, salvar
import requests

EST = os.path.join(RAIZ, "estado.json")
A = Amb(); A.login()
st = carregar(EST)
if not st.get("sonda"):
    st["sonda"] = A.criar_maestro("DeskMail - Sonda", "Sonda temporaria do DeskMail (pode apagar).")
    salvar(EST, st)
ch = st["sonda"]
MODO = sys.argv[1] if len(sys.argv) > 1 else "eco"

ECO = r'''#python,response!
import json, time, socket
b = memoria.get("BEGIN_init")
t0 = time.time()
info = {"tipo": str(type(b).__name__), "begin": b, "chaves_memoria": sorted(list(memoria.keys()))}
info.pop("begin", None) if str(b.get("curto") or "") else None
for mod in ("smtplib", "ssl", "email", "email.mime.text", "email.parser", "imaplib", "poplib", "socket", "html", "quopri", "urllib.parse", "uuid", "secrets"):
    try:
        __import__(mod)
        info["imp_" + mod] = "ok"
    except Exception as e:
        info["imp_" + mod] = "erro " + str(e)[:60]
for host, porta in (("imap.gmail.com", 993), ("smtp.gmail.com", 587), ("smtp.gmail.com", 465)):
    try:
        s = socket.create_connection((host, porta), timeout=8)
        s.close()
        info["sock_%s_%d" % (host, porta)] = "ok"
    except Exception as e:
        info["sock_%s_%d" % (host, porta)] = "erro " + str(e)[:80]
try:
    import imaplib
    m = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    info["imap_banner"] = str(m.welcome)[:60]
    m.logout()
except Exception as e:
    info["imap_banner"] = "erro " + str(e)[:80]
info["ms"] = int((time.time() - t0) * 1000)
response = info
'''

GIF = "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
IMG = '''#python,response!
response = {"type": "image/gif", "base64": "%s"}
''' % GIF

HTML_TXT = ("<!DOCTYPE htm>\n<html lang=\"pt-BR\">\n<head>\n<meta charset=\"UTF-8\">\n<meta http-equiv=\"refresh\" content=\"0;url=https://www.iagentics.com.br/\">\n"
            "<title>x</title>\n</head>\n<body>\n<p>{{BEGIN_init.u}}</p>\n</body>\n</html>\n")


def fluxo(blocos):
    cfg = [{"name": "BEGIN_init", "response_model": []}]
    tree = "BEGIN_init;"
    pai = "BEGIN_init"
    for nome, j in blocos:
        cfg.append({"name": nome, "jsonata": j, "response_model": {}})
        pai = pai + "." + nome
        tree += pai + ";"
    return {"config": cfg, "tree": tree, "constants": [], "cron": []}


if MODO == "eco":
    fl = fluxo([("PARSE_Eco", ECO)])
elif MODO == "img":
    fl = fluxo([("PARSE_Img", IMG)])
elif MODO == "html":
    fl = fluxo([("PARSE_Html", HTML_TXT)])
elif MODO == "tempo":
    fl = fluxo([("PARSE_Tempo", "#python,response!\nimport time\nt=time.time()\nn=int(str(memoria.get('BEGIN_init',{}).get('s') or '1'))\ntime.sleep(n)\nresponse={'dormiu':n,'ms':int((time.time()-t)*1000)}\n")])
    A.put_fluxo(ch, fl)
    tok = A.pull(ch)[0]["TMaestro"]["Token"]
    for s in (20, 45, 80, 150):
        t0 = time.time()
        try:
            r = requests.post(tok, json={"s": s}, timeout=400)
            print("sleep %d -> %s %.1fs %s" % (s, r.status_code, time.time() - t0, r.text[:150]))
        except Exception as e:
            print("sleep %d -> erro %.1fs %s" % (s, time.time() - t0, e))
    sys.exit(0)
elif MODO == "crons":
    for c in A.lista("/CronMaestro"):
        x = A.um("/CronMaestro", c["Chave"])
        print(c["Chave"], c.get("Nome"), (x.get("TCron") or {}).get("Timer"), c.get("ProximoEnvio"))
    sys.exit(0)
elif MODO == "ctype":
    variantes = [
        ("py_str_html", "#python,response!\nresponse = '<!DOCTYPE html><html><head><meta http-equiv=\"refresh\" content=\"0;url=https://iagentics.com.br\"></head><body>ir</body></html>'\n"),
        ("py_str_plain", "#python,response!\nresponse = 'ola mundo'\n"),
        ("py_dict_img", "#python,response!\nresponse = {'type':'image/gif','base64':'%s'}\n" % GIF),
    ]
    for nome, code in variantes:
        A.put_fluxo(ch, fluxo([("PARSE_V", code)]))
        tk = A.pull(ch)[0]["TMaestro"]["Token"]
        r = requests.post(tk, json={}, timeout=90, allow_redirects=False)
        print("%-14s %s ct=%s len=%d corpo=%s" % (nome, r.status_code, r.headers.get("content-type"), len(r.content), repr(r.text[:120])))
    sys.exit(0)
A.put_fluxo(ch, fl)
d, f = A.pull(ch)
tok, get = d["TMaestro"]["Token"], d["TMaestro"]["TokenGet"]
print("Token termina com ...%s | TokenGet difere do Token: %s" % (tok[-6:], tok != get))
print("TokenGet tem '?':", "?" in get)
for rot, fn in (("GET query", lambda: requests.get(get + ("&" if "?" in get else "?") + "e=abc123&u=https%3A%2F%2Fx.com%2Fa%3Fb%3D1", timeout=90, allow_redirects=False)),
                ("GET Token+query", lambda: requests.get(tok + ("&" if "?" in tok else "?") + "e=abc123", timeout=90, allow_redirects=False)),
                ("POST json", lambda: requests.post(tok, json={"e": "abc123", "curto": "1"}, timeout=90))):
    t0 = time.time()
    try:
        r = fn()
        print("\n== %s: %s %.1fs content-type=%s len=%d" % (rot, r.status_code, time.time() - t0, r.headers.get("content-type"), len(r.content)))
        print("   headers:", {k: v for k, v in r.headers.items() if k.lower() in ("location", "cache-control", "access-control-allow-origin")})
        print("   corpo:", r.text[-1500:].replace(tok, "<TOKEN>").replace(get, "<TOKENGET>"))
    except Exception as e:
        print("== %s: erro %s" % (rot, e))
