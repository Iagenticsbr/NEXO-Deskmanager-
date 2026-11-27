import sys, json, io, time, base64, hmac, hashlib
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\nexo-regressao")
import urllib.request, ssl
from dm_deploy import pull
d, f, t = pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
SECRET = C["CST_NX_SECRET"]
FR = json.loads(base64.b64decode(C["CST_NX_FRAMES_B64"]).decode())
ctx = ssl.create_default_context()


def sign(email, nome):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def call(p):
    r = urllib.request.Request(FR["adm"].replace("&get=true", ""), data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.time()
    try:
        return "%.1fs " % (time.time() - t0) + urllib.request.urlopen(r, context=ctx, timeout=170).read().decode("utf-8", "replace")
    except Exception as e:
        return "ERR %s" % e


o = io.open("probe_mia_out.txt", "w", encoding="utf-8")
cases = [("ronaldo.bueno@iagentics.com.br", "Ronaldo Bueno", ""), ("ronaldo.bueno@iagentics.com.br", "Ronaldo Bueno", "Resuma a operação de ponta a ponta"),
         ("ronaldo.bueno@iagentics.com.br", "Ronaldo Bueno", "Onde estão os gargalos?"), ("ronaldo.bueno@iagentics.com.br", "Ronaldo Bueno", "Rastrear RC-7995F1FA62F64704-01"),
         ("rodrigo.costa@iagentics.com.br", "Rodrigo Bueno", ""), ("rodrigo.costa@iagentics.com.br", "Rodrigo Bueno", "Onde está minha última requisição?"),
         ("rodrigo.costa@iagentics.com.br", "Rodrigo Bueno", "Preciso de 5 monitores para o financeiro"), ("rodrigo.costa@iagentics.com.br", "Rodrigo Bueno", "Qual o prazo médio de entrega de um notebook?"),
         ("ninguem@x.com", "Ninguem", "")]
for em, nm, q in cases:
    o.write("## %s | %r\n%s\n\n" % (em, q, call({"acao": "MiaHome", "ctx": sign(em, nm), "pergunta": q})[:2500]))
o.write("sem ctx: %s\n" % call({"acao": "MiaHome", "pergunta": "oi"}))
o.close()
