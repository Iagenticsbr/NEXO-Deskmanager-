# -*- coding: utf-8 -*-
"""So leitura: GET da pagina do 8531 e confere formato (text/html) e se o botao do IAG-318 esta la."""
import os, json, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(AQUI, "live2", "8531_original.json"), encoding="utf-8"))["TMaestro"]
url = d.get("TokenGet") or (d["Token"] + "&get=true")
r = requests.get(url, timeout=120)
print("status", r.status_code, "| content-type", r.headers.get("content-type"), "| len", len(r.text))
print("comeca com HTML:", r.text.lstrip()[:1] == "<", "| botao IAG-318:", "rep_rfq_btn" in r.text, "| script IAG-318:", "IAG-318" in r.text, "| logo:", "IAG-318-LOGO" in r.text)
