# -*- coding: utf-8 -*-
"""So leitura: pede a casca do Nexo (8533) como o Painel do Desk pede (operador_cod) e salva o HTML."""
import os, json, glob, base64, requests
AQUI = os.path.dirname(os.path.abspath(__file__))
o = open(os.path.join(AQUI, "_casca.txt"), "w", encoding="utf-8")
bk = sorted(glob.glob(r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills\backups_desk\iagenticshmg-*"))[-1]
tm = json.load(open(glob.glob(os.path.join(bk, "maestros", "8533-*"))[0], encoding="utf-8"))["TMaestro"]
url = tm["Token"]
for body in ({"prefixo": "iagenticshmg", "operador_cod": "13", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt-br", "modo_escuro": "N"},):
    r = requests.post(url, json=body, timeout=180)
    t = r.content.decode("utf-8", "replace")
    print("status", r.status_code, r.headers.get("content-type"), len(t), t[:120].replace("\n", " "), file=o)
    try:
        j = r.json()
        h = base64.b64decode(j.get("base64") or j.get("BASE64") or "").decode("utf-8", "replace")
    except Exception:
        h = t
    open(os.path.join(AQUI, "casca.html"), "w", encoding="utf-8").write(h)
    print("html", len(h), "| tem #mi:", 'id="mi"' in h, "| NX_CTX:", "NX_CTX" in h, "| spend:", h.count("/spend"), file=o)
print("FIM", file=o)
