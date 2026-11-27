import sys, json, io, base64, hmac, hashlib, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\nexo-regressao")
import urllib.request, ssl
from dm_deploy import pull
d, f, t = pull("8238")
C = {c["key"]: c["value"] for c in f["constants"]}
url = C["CST_MAESTRO_URL"]
ctx = ssl.create_default_context()
SECRET = C["CST_NX_SECRET"]


def sign(email):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": "X", "x": int(time.time()) + 600}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new(SECRET.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig


def call(url, p):
    r = urllib.request.Request(url, data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        return urllib.request.urlopen(r, context=ctx, timeout=120).read().decode("utf-8", "replace")
    except Exception as e:
        return "ERR %s %s" % (e, getattr(e, "read", lambda: b"")()[:300])


o = io.open("probe_cfg_out.txt", "w", encoding="utf-8")
o.write("maestro url host ok: %s\n" % url.split("?")[0])
o.write("listar_aprovadores: %s\n" % call(url, {"case": "listar_aprovadores"})[:600])
adm = json.load(open("tok8784.json"))["url8784"]
M = "ronaldo.bueno@iagentics.com.br"
o.write("LerConfigNexo master: %s\n" % call(adm, {"acao": "LerConfigNexo", "ctx": sign(M)})[:300])
o.write("LerConfigNexo sem ctx: %s\n" % call(adm, {"acao": "LerConfigNexo"})[:300])
o.close()
