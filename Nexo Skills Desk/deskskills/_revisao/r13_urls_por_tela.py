# -*- coding: utf-8 -*-
"""R13 - Quais URLs/tokens de outros Maestros cada tela embute (SOMENTE LEITURA; nao imprime tokens: so o id do Maestro).
Cruza com o perfil minimo que a casca exige para cada frame."""
import sys, re, json, base64, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd

d, f, tok = dd.pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())
ALLOW = {"alc": "comprador", "rfq": "comprador", "spend": "comprador", "apr": "gestor", "adm": "solicitante(master p/ abas admin)", "cfg": "master", "torre": "master",
         "mia": "solicitante", "minhas": "solicitante", "ausencia": "gestor", "destravar": "superaprovador"}
ctx = ssl.create_default_context()
RX = re.compile(r"iagentics\.(\d{4})\.[A-Za-z0-9]{20,}")
RX_URL = re.compile(r"https://[a-z0-9]+\.lambda-url\.[a-z0-9-]+\.on\.aws/\?token=iagentics\.(\d{4})\.")
RX_MAIL = re.compile(r"iagentics\.(\d{4})\.[A-Za-z0-9]+@desk\.ms")
print("frame -> maestro(url do frame) | perfil minimo | URLs de webhook embutidas na pagina (id do Maestro) | enderecos de e-mail de captura")
vistos = {}
for k, u in FR.items():
    mid = RX_URL.search(u).group(1) if RX_URL.search(u) else "?"
    try:
        req = urllib.request.Request(u + ("&" if "?" in u else "?") + "_v=1", method="GET")
        h = urllib.request.urlopen(req, context=ctx, timeout=90).read().decode("utf-8", "replace")
    except Exception as e:
        print(k, "ERRO", str(e)[:80]); continue
    urls = sorted(set(RX_URL.findall(h)))
    outros = [x for x in urls if x != mid]
    mails = sorted(set(RX_MAIL.findall(h)))
    seg = "sem auth" if "NX_CTX" not in h else "usa NX_CTX"
    vistos[k] = {"maestro": mid, "perfil": ALLOW.get(k), "urls": urls, "mails": mails, "ctx": "NX_CTX" in h, "bytes": len(h)}
    print("%-10s -> %s | %-34s | urls=%s | mail=%s | %s | %dKB" % (k, mid, ALLOW.get(k), urls, mails, seg, len(h) // 1024))
# o proprio shell / formulario
shell = [b for b in f["config"] if b["name"] == "PARSE_External_MiniApp"][0]["jsonata"]
print("\ncasca (todos veem): urls embutidas =", sorted(set(RX_URL.findall(shell))), "| mails =", sorted(set(RX_MAIL.findall(shell))))
json.dump(vistos, open("r13_urls_por_tela.json", "w"), indent=1)
