# -*- coding: utf-8 -*-
"""R21 (SO LEITURA): salva as paginas servidas do 8704 (embed que funciona) e do 8923, respondendo ao POST com o contexto do Painel."""
import sys, os, json, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
AQUI = os.path.dirname(os.path.abspath(__file__))
CTX = {"prefixo": "iagentics", "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}
for k in ("8704", "8653", "8923"):
    d, f, _ = dd.pull(k)
    req = urllib.request.Request(d["TMaestro"]["Token"], data=json.dumps(CTX).encode(), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=120) as r:
        b = r.read().decode("utf-8", "replace")
        print(k, r.status, r.headers.get("Content-Type"), len(b), "| headers:", {h: v for h, v in r.headers.items() if h.lower().startswith(("access", "content-sec", "x-frame"))})
    open(os.path.join(AQUI, "r20_inv", "served_%s.html" % k), "w", encoding="utf-8").write(b)
