# -*- coding: utf-8 -*-
"""R21 (SO LEITURA): como o 8653 (embed de Painel que funciona) devolve a pagina."""
import sys, re, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
import dm_deploy as dd
d, f, _ = dd.pull("8653"); m = d["TMaestro"]
r = urllib.request.urlopen(m["TokenGet"], context=ssl.create_default_context(), timeout=90); t = r.read().decode()
print("GET", r.headers.get("Content-Type"), len(t), t[:80])
src = dd.bloco(f, "PARSE_Router")["jsonata"]
for mm in re.finditer(r"base64|text/html", src):
    print("---- pos", mm.start()); print(src[max(0, mm.start() - 400):mm.start() + 200])
print("---- fim do codigo:"); print(src[-900:])
