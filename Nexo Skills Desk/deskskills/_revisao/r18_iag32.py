# -*- coding: utf-8 -*-
"""R18: IAG-32 (mia_chat) - a falha vem do meu deploy ou da IA? (1) diff do PARSE_App antes/depois; (2) mia_chat ao vivo com variacoes."""
import sys, json, time, hmac, hashlib, base64, glob, difflib, urllib.request, ssl
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd
d, f, tok = dd.pull("8238")
by = {b["name"]: b for b in f["config"]}
atual = by["PARSE_App"]["jsonata"]
bk = sorted(glob.glob(r"backups\R18-DESC-FORN-8238-*\maestro-8238-pre.json"))[-1]
antes = {b["name"]: b for b in json.loads(json.load(open(bk, encoding="utf-8"))["TMaestro"]["Fluxo"])["config"]}["PARSE_App"]["jsonata"]
dif = [l for l in difflib.unified_diff(antes.split("\n"), atual.split("\n"), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
print("linhas diferentes entre PARSE_App antes/depois do R18:", len(dif))
for l in dif:
    print("   ", l[:130])
C = {c["key"]: c["value"] for c in f["constants"]}
sess, ttl, url = C["CST_SESSION_SECRET"], int(C.get("CST_SESSION_TTL", "1800") or "1800"), C["CST_MAESTRO_URL"]
sslc = ssl.create_default_context()


def ctok():
    pl = {"u": "1", "c": "", "exp": int(time.time()) + ttl, "n": "audit" + str(time.time())}
    part = base64.urlsafe_b64encode(json.dumps(pl, separators=(",", ":")).encode()).decode().rstrip("=")
    return part + "." + base64.urlsafe_b64encode(hmac.new(sess.encode(), part.encode(), hashlib.sha256).digest()).decode().rstrip("=")


def mia(conv):
    r = urllib.request.urlopen(urllib.request.Request(url, data=json.dumps({"case": "mia_chat", "context_token": ctok(), "mensagens": conv}).encode(), headers={"Content-Type": "application/json"}, method="POST"), context=sslc, timeout=120)
    j = json.loads(r.read().decode())
    j = j.get("RESPONSE_BODY", j)
    if isinstance(j, str):
        j = json.loads(j)
    return j


CASOS = {
    "teste do regress (05/06)": [{"autor": "user", "texto": "Preciso de 2 cadeiras, R$ 800 cada, urgencia media, centro de custo ADM-200, justificativa: novos colaboradores"}, {"autor": "mia", "texto": "Para quando voce precisa?"}, {"autor": "user", "texto": "preciso para 05/06"}],
    "mesma conversa, data 15/11": [{"autor": "user", "texto": "Preciso de 2 cadeiras, R$ 800 cada, urgencia media, centro de custo ADM-200, justificativa: novos colaboradores"}, {"autor": "mia", "texto": "Para quando voce precisa?"}, {"autor": "user", "texto": "preciso para 15/11"}],
    "pedido simples": [{"autor": "user", "texto": "Quero comprar 10 canetas azuis"}],
}
for tag, conv in CASOS.items():
    res = []
    for _ in range(3):
        try:
            j = mia(conv)
            res.append("ok:%s" % j.get("tipo") if j.get("ok") else "ERRO:%s" % str(j.get("error"))[:50])
        except Exception as e:
            res.append("EXC:%s" % str(e)[:40])
        time.sleep(0.5)
    print("%-30s %s" % (tag, " | ".join(res)))
