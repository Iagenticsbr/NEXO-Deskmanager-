"""IAG-32 teste real: mia_chat com datas BR via webhook do 8238 (context_token forjado
com CST_SESSION_SECRET). Verifica que a MIA devolve data em AAAA-MM-DD e confirma ambigua."""
import sys, json, io, time, base64, hmac, hashlib
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\nexo-regressao")
import urllib.request, ssl
from dm_deploy import pull

d, f, t = pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
URL = C["CST_MAESTRO_URL"]
SESSION_SECRET = C["CST_SESSION_SECRET"]
TTL = int(C.get("CST_SESSION_TTL", "1800") or "1800")
ctx = ssl.create_default_context()


def b64url(raw):
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def ctok(uid="1", cid=""):
    payload = {"u": str(uid), "c": str(cid), "exp": int(time.time()) + TTL, "n": "test" + str(time.time())}
    part = b64url(json.dumps(payload, separators=(",", ":")).encode())
    sig = b64url(hmac.new(SESSION_SECRET.encode(), part.encode("ascii"), hashlib.sha256).digest())
    return part + "." + sig


def call(payload):
    r = urllib.request.Request(URL.replace("&get=true", ""), data=json.dumps(payload).encode(),
                               headers={"Content-Type": "application/json"}, method="POST")
    try:
        return json.loads(urllib.request.urlopen(r, context=ctx, timeout=170).read().decode("utf-8", "replace"))
    except Exception as e:
        return {"_erro": str(e)}


def mia(conversa):
    return call({"case": "mia_chat", "context_token": ctok(), "mensagens": conversa})


o = io.open("iag32_live_out.txt", "w", encoding="utf-8")
r0 = call({"case": "mia_chat", "context_token": "lixo.invalido", "mensagens": [{"autor": "user", "texto": "oi"}]})
o.write("1 token invalido -> %s\n\n" % json.dumps(r0, ensure_ascii=False)[:300])

conv = [
    {"autor": "user", "texto": "Preciso de 3 notebooks Dell para o TI, R$ 5000 cada, urgencia alta, centro de custo TI-100, justificativa: reposicao de equipamentos quebrados"},
    {"autor": "mia", "texto": "Para quando voce precisa?"},
    {"autor": "user", "texto": "para 25/12/2026"},
]
r2 = mia(conv)
o.write("2 data 25/12/2026 -> %s\n\n" % json.dumps(r2, ensure_ascii=False)[:1500])

conv3 = [
    {"autor": "user", "texto": "Preciso de 2 cadeiras de escritorio, R$ 800 cada, urgencia media, centro de custo ADM-200, justificativa: novos colaboradores"},
    {"autor": "mia", "texto": "Para quando voce precisa?"},
    {"autor": "user", "texto": "preciso para 05/06"},
]
r3 = mia(conv3)
o.write("3 data ambigua 05/06 -> %s\n\n" % json.dumps(r3, ensure_ascii=False)[:1500])

conv4 = [
    {"autor": "user", "texto": "Preciso de 1 licenca do Office 365, R$ 1200, urgencia baixa, centro de custo TI-100, justificativa: novo colaborador"},
    {"autor": "mia", "texto": "Para quando?"},
    {"autor": "user", "texto": "daqui a 10 dias"},
]
r4 = mia(conv4)
o.write("4 relativa 'daqui a 10 dias' -> %s\n\n" % json.dumps(r4, ensure_ascii=False)[:1500])
o.close()
print("DONE - veja iag32_live_out.txt")
