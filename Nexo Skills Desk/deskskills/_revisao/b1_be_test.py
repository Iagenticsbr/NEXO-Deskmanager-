import json, urllib.request, ssl, base64, hmac, hashlib, time, sys
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
from _dm_conn import login, api_post, HOST_ENV
CTX = ssl.create_default_context()
tok = login()
d = json.loads(api_post(tok, "/Maestro", {"Chave": "8238"}, extra={"Origem": "Construtor", "App": "Ticket"}, host=HOST_ENV))
f = json.loads(d["TMaestro"]["Fluxo"])
CST = {c["key"]: c["value"] for c in f["constants"]}
FR = json.loads(base64.b64decode(CST["CST_NX_FRAMES_B64"]).decode())
rfq = FR["rfq"]

def http(url, payload):
    req = urllib.request.Request(url.replace("&get=true",""), data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, context=CTX, timeout=170).read().decode("utf-8","replace"))

r = http(rfq, {"acao":"Listar","chaveOperador":"","papel":""})
assert r["ok"]=="S", r
D = json.loads(r["dados_json"])
lista = D["rfqs"]
kpis = D.get("kpis")
print("total rfqs:", len(lista))
print("kpis:", kpis)
# amostra de 3
for q in lista[:3]:
    print({k:q.get(k) for k in ("rfq","status","status_detalhado","data_criacao_rfq","dias_aberto","criticidade","criticidade_nivel","convidados","respondidos","fornecedores_cotados","aberta")})
# checagens de consistencia
abertas = [x for x in lista if x.get("aberta")]
criticos = [x for x in abertas if int(x.get("criticidade_nivel") or 0)>=3]
prazos=[int(x["dias_aberto"]) for x in abertas if x.get("dias_aberto") is not None]
pm = int(round(sum(prazos)/len(prazos))) if prazos else 0
assert kpis["abertas"]==len(abertas), (kpis["abertas"],len(abertas))
assert kpis["itens_criticos"]==len(criticos)
assert kpis["prazo_medio_dias"]==pm, (kpis["prazo_medio_dias"],pm)
assert kpis["total"]==len(lista)
# status distintos
from collections import Counter
print("status_detalhado dist:", dict(Counter(x["status_detalhado"] for x in lista)))
# todo card tem os 3 dados do IAG-43
semdados=[x["rfq"] for x in lista if x.get("data_criacao_rfq") is None or ("dias_aberto" not in x) or ("criticidade" not in x)]
print("cards sem os 3 dados (data pode ser vazia mas chave existe):", semdados[:5])
print("OK KPIs batem com a lista")
