# -*- coding: utf-8 -*-
"""Prints da tela "Visao geral e dashboards" (8543, iagenticshmg). So leitura.

Abre o HTML servido pelo webhook do 8543, injeta NX_CTX assinado para o email
informado (o proprio Maestro confere se e master) e tira print de cada aba.

uso: python shots.py <pasta_saida> [email]
Le a URL do 8543 e as constantes do 8533 do backup mais recente do hmg.
Nao grava nada no Desk e nao imprime segredos.
"""
import sys, os, json, glob, base64, hmac, hashlib, time
from playwright.sync_api import sync_playwright

DESK = r"C:\Users\MARCOS\Downloads\CICD\nexo-desk\NEXO-Deskmanager--main\NEXO-Deskmanager--main\Nexo Skills Desk\deskskills"
SAIDA = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "prints")
EMAIL = (sys.argv[2] if len(sys.argv) > 2 else "marcos.farinha@iagenticsbr.com").lower()
NOME = "Marcos Farinha"
TABS = ["geral", "uso", "saving", "neg", "est", "hrfq", "hrc", "hsp"]

bk = sorted(glob.glob(os.path.join(DESK, "backups_desk", "iagenticshmg-*")))[-1]
m8543 = json.load(open(glob.glob(os.path.join(bk, "maestros", "8543-*"))[0], encoding="utf-8"))["TMaestro"]
m8533 = json.loads(json.load(open(glob.glob(os.path.join(bk, "maestros", "8533-*"))[0], encoding="utf-8"))["TMaestro"]["Fluxo"])
CST = {c["key"]: c["value"] for c in m8533["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
URL = m8543.get("TokenGet") or (m8543["Token"] + "&get=true")


def sign(email, nome, ttl=3600):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl},
                                               separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


NX = {"nome": NOME, "email": EMAIL, "op": "4", "perfis": ["master"], "ctx": sign(EMAIL, NOME)}
INIT = "window.NX_CTX=" + json.dumps(NX, ensure_ascii=False) + ";"

os.makedirs(SAIDA, exist_ok=True)
logs = []
with sync_playwright() as p:
    try:
        b = p.chromium.launch(channel="chrome", headless=True)  # Chrome instalado na maquina
    except Exception:
        b = p.chromium.launch(channel="msedge", headless=True)
    for W, H in [(1366, 768)]:
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.on("pageerror", lambda e: logs.append("[pageerror] %s" % str(e)[:200]))
        pg.on("console", lambda msg: logs.append("[console] %s" % msg.text[:200]) if msg.type == "error" else None)
        pg.add_init_script(INIT)
        pg.goto(URL, timeout=90000)
        try:
            pg.wait_for_selector('[role=tab][data-tab="geral"]', timeout=30000)
        except Exception as e:
            logs.append("[sem abas] %s" % str(e)[:120])
            pg.screenshot(path=os.path.join(SAIDA, "FALHA.png"), full_page=True)
            continue
        pg.wait_for_timeout(15000)  # Dashboards + Resumo + Historicos
        for t in TABS:
            pg.click('[role=tab][data-tab="%s"]' % t)
            pg.wait_for_timeout(1500)
            pg.screenshot(path=os.path.join(SAIDA, "%02d_%s.png" % (TABS.index(t) + 1, t)), full_page=True)
        pg.close()
    b.close()

print("prints em", SAIDA)
print("\n".join(logs) or "sem erros JS")
