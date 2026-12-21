# -*- coding: utf-8 -*-
"""So leitura do Desk: regrava live4/pagina_publicada.html lendo como UTF-8 e diz se as copias antigas
(live2/live3, usadas nos prints da IAG-318) tinham acento quebrado."""
import os, json, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
RUIM = ("\u00c3\u00a7", "\u00c3\u00a3", "\u00c3\u00b5")
for pasta in ("live2", "live3", "live4"):
    f = os.path.join(AQUI, pasta, "pagina_publicada.html")
    if os.path.exists(f):
        t = open(f, encoding="utf-8").read()
        print(pasta, "acento quebrado:", any(x in t for x in RUIM))
d = json.load(open(os.path.join(AQUI, "live4", "8531_original.json"), encoding="utf-8"))["TMaestro"]
r = requests.get(d.get("TokenGet") or (d["Token"] + "&get=true"), timeout=60)
t = r.content.decode("utf-8")
assert "IAG-313-NOTIF" in t
open(os.path.join(AQUI, "live4", "pagina_publicada.html"), "w", encoding="utf-8").write(t)
print("live4 regravada | acento quebrado:", any(x in t for x in RUIM))
