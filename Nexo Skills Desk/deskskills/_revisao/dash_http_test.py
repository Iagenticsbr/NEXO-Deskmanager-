# -*- coding: utf-8 -*-
"""Teste HTTP real da acao Dashboards no webhook do 8704 (ctx master, negativas)."""
import sys, json, base64, hmac, hashlib, time, ssl, urllib.request
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV

CTX = ssl.create_default_context()
URL = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/?token=iagentics.8704.KYorlNXSRz9PTKmj2ZcdiL4veOXCJcIys3xWJZYVh966nCFTsGnUdpWENUMlASVQ"

TOKEN = login()
d = json.loads(api_post(TOKEN, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
f = json.loads(d["TMaestro"]["Fluxo"])
CST = {c["key"]: c["value"] for c in f["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
MASTER = MASTERS[0]

def sign(email, nome="Teste", ttl=3600, secret=None):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new((secret or SECRET).encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig

def post(payload, timeout=170):
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=timeout).read().decode("utf-8", "replace"))

buf = []
# master valido
r = post({"acao": "Dashboards", "dias": 0, "ctx": sign(MASTER, "Ronaldo Bueno")})
buf.append("master ok=%s erro=%s" % (r.get("ok"), r.get("erro")))
assert r.get("ok") == "S", r
dd = json.loads(r["dados_json"])
secoes = ["kpis", "uso_por_area", "uso_por_usuario", "saving", "negociacoes", "estrategico"]
for s in secoes:
    assert s in dd, "faltou secao " + s
buf.append("secoes presentes: " + ", ".join(secoes))
buf.append("kpis via HTTP: " + json.dumps(dd["kpis"], ensure_ascii=False))
buf.append("estrategico.insights: " + json.dumps(dd["estrategico"]["insights"], ensure_ascii=False))

# negativas
for nome, ctx in (("sem ctx", ""), ("forjado", sign(MASTER) + "x"), ("expirado", sign(MASTER, ttl=-10)), ("nao-master", sign("qualquer@x.com")), ("secret errado", sign(MASTER, secret="errado"))):
    rr = post({"acao": "Dashboards", "ctx": ctx})
    buf.append("NEG %s -> ok=%s erro=%s" % (nome, rr.get("ok"), rr.get("erro")))
    assert rr.get("ok") == "N", "%s deveria negar" % nome

# Resumo ainda funciona (compatibilidade)
rres = post({"acao": "Resumo", "ctx": sign(MASTER)})
buf.append("Resumo ok=%s (compat)" % rres.get("ok"))
assert rres.get("ok") == "S", rres

# dias=30
r30 = post({"acao": "Dashboards", "dias": 30, "ctx": sign(MASTER)})
d30 = json.loads(r30["dados_json"])
buf.append("dias=30 rcs_total=%s (vs tudo=%s)" % (d30["kpis"]["rcs_total"], dd["kpis"]["rcs_total"]))

open(r"C:\Users\Bueno\Documents\deskskills\_revisao\dash_http_out.txt", "w", encoding="utf-8").write("\n".join(buf))
print("TODOS OS TESTES HTTP PASSARAM")
