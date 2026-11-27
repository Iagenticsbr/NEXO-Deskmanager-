# -*- coding: utf-8 -*-
"""Compila o bloco PARSE_Dashboards e roda logica() localmente com memoria real (token + ctx master)."""
import sys, json, base64, hmac, hashlib, time
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
import dash_backend

code = dash_backend.DASHBOARDS
# 1. compila (ignora a 1a linha #python,resultado!)
compile(code.split("\n", 1)[1], "dash", "exec")
print("compile OK")

TOKEN = login()

def pull_fluxo(chave):
    d = json.loads(api_post(TOKEN, "/Maestro", {"Chave": str(chave)}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
    return json.loads(d["TMaestro"]["Fluxo"])

F8238 = pull_fluxo(8238)
CST = {c["key"]: c["value"] for c in F8238["constants"]}
SECRET = str(CST["CST_NX_SECRET"])
MASTERS = [x.strip().lower() for x in str(CST["CST_NX_MASTERS"]).split(",") if x.strip()]
MASTER = MASTERS[0]

def sign(email, nome="Teste", ttl=3600, secret=None):
    part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = base64.urlsafe_b64encode(hmac.new((secret or SECRET).encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return part + "." + sig

# precisa do access_token da Tables API (igual ao PARSE_Authorization). Reusa o login do packaging.
# PARSE_Authorization usa CRON_comprai_auth.access_token; no runtime isso e o token da api.desk.ms.
AUTH = TOKEN

def run(ctx, dias=0):
    g = {}
    memoria = {"BEGIN_init": {"acao": "Dashboards", "ctx": ctx, "dias": dias},
               "PARSE_Authorization": {"Authorization": AUTH},
               "PARSE_ConfigNX": {"nx_secret": SECRET, "nx_masters": ",".join(MASTERS)}}
    g["memoria"] = memoria
    exec(code.split("\n", 1)[1], g)
    return g["resultado"]

# master valido
r = run(sign(MASTER, "Ronaldo Bueno"))
print("master ok=", r.get("ok"), "erro=", r.get("erro"))
assert r.get("ok") == "S", r
d = json.loads(r["dados_json"])
buf = ["=== KPIs ===", json.dumps(d["kpis"], ensure_ascii=False, indent=1),
       "=== uso_por_area.centro_custo (top) ===", json.dumps(d["uso_por_area"]["centro_custo"][:5], ensure_ascii=False, indent=1),
       "=== uso_por_usuario (top) ===", json.dumps(d["uso_por_usuario"][:5], ensure_ascii=False, indent=1),
       "=== saving.por_cotacao ===", json.dumps(d["saving"]["por_cotacao"], ensure_ascii=False, indent=1),
       "=== saving.por_categoria ===", json.dumps(d["saving"]["por_categoria"], ensure_ascii=False, indent=1),
       "saving.nota=" + repr(d["saving"]["nota"]),
       "=== negociacoes.finalizadas (top3) ===", json.dumps(d["negociacoes"]["finalizadas"][:3], ensure_ascii=False, indent=1),
       "=== negociacoes.em_andamento (top3) ===", json.dumps(d["negociacoes"]["em_andamento"][:3], ensure_ascii=False, indent=1),
       "=== estrategico ===", json.dumps(d["estrategico"], ensure_ascii=False, indent=1)]
open(r"C:\Users\Bueno\Documents\deskskills\_revisao\dash_local_out.txt", "w", encoding="utf-8").write("\n".join(buf))

# negativas
neg = []
neg.append(("sem ctx", run("")))
neg.append(("forjado", run(sign(MASTER) + "x")))
neg.append(("expirado", run(sign(MASTER, ttl=-10))))
neg.append(("nao-master", run(sign("qualquer@x.com"))))
neg.append(("secret errado", run(sign(MASTER, secret="errado"))))
res = []
for nome, rr in neg:
    res.append("%s -> ok=%s erro=%s" % (nome, rr.get("ok"), rr.get("erro")))
    assert rr.get("ok") == "N", "%s deveria negar" % nome
open(r"C:\Users\Bueno\Documents\deskskills\_revisao\dash_neg_out.txt", "w", encoding="utf-8").write("\n".join(res))
print("negativas OK:", len(neg))
print("escrito dash_local_out.txt e dash_neg_out.txt")
