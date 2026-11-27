"""Testa NAO-DESTRUTIVAMENTE se o deploy real (metodo PUT via FluxoMConstrutor)
aceita o 8238 atual (254k). Reenvia conteudo IDENTICO (idempotente). Se o PUT
passar onde o POST deu 413, o deploy do IAG-39 pode ser feito por Python tambem.
"""
import json, urllib.parse, base64, ssl, urllib.request, urllib.error
from _dm_conn import login, api_post, HOST_ENV, HOST_API

token = login()
raw = api_post(token, "/Maestro", {"Chave": "8238"},
               extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV)
d = json.loads(raw)
fluxo = json.loads(d["TMaestro"]["Fluxo"])
fj = json.dumps(fluxo, ensure_ascii=False)
fb = base64.b64encode(urllib.parse.quote(fj, safe='').encode()).decode()
dados = {"TMaestro": {"Chave": "008238", "Fluxo": fb, "Panel": "FluxoMConstrutor"}}
body = "Dados=" + urllib.parse.quote(json.dumps(dados), safe='') + "&Menu=FluxoMConstrutor&App=Ticket"

ctx = ssl.create_default_context()
H = {"Authorization": token,
     "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
     "X-Requested-With": "XMLHttpRequest"}

def tenta(host, metodo):
    req = urllib.request.Request(host + "/Maestro", data=body.encode(), headers=H, method=metodo)
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=90) as r:
            return "%s %s -> OK %d %s" % (metodo, host, r.status, r.read().decode('utf-8','replace')[:120])
    except urllib.error.HTTPError as e:
        return "%s %s -> HTTP %d" % (metodo, host, e.code)
    except Exception as e:
        return "%s %s -> ERR %s" % (metodo, host, str(e)[:80])

res = []
res.append("body_len=%d fb_len=%d" % (len(body), len(fb)))
res.append(tenta(HOST_ENV, "PUT"))
res.append(tenta(HOST_API, "PUT"))
open("_put_probe.txt", "w", encoding="utf-8").write("\n".join(res))
print("\n".join(res))
