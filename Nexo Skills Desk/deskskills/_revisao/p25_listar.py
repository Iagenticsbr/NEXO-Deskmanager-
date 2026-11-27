import re, json, urllib.request, ssl, time
src = open("live/served_8195.html", encoding="utf-8").read()
W95 = re.search(r'W95="([^"]+)"', src).group(1)
ctx = ssl.create_default_context()
def call(payload):
    t0 = time.time()
    r = urllib.request.Request(W95, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    body = urllib.request.urlopen(r, context=ctx, timeout=170).read().decode("utf-8", "replace")
    d = json.loads(body)
    dj = json.loads(d.get("dados_json") or "{}")
    return "%.1fs ok=%s rfqs=%s fila_gestor=%s/%s filtro=%s erro=%s" % (time.time() - t0, d.get("ok"), len(dj.get("rfqs", [])), len(dj.get("fila_gestor_rcs", [])), len(dj.get("fila_gestor_rfqs", [])), dj.get("filtro_aplicado"), d.get("erro"))
for p in [{"acao": "Listar", "chaveOperador": "", "papel": ""}, {"acao": "Listar", "chaveOperador": "4", "papel": ""}, {"acao": "Listar", "chaveOperador": "4", "papel": "gestor"}, {"acao": "Listar", "chaveOperador": "999", "papel": ""}]:
    try:
        print(p, "->", call(p))
    except Exception as e:
        print(p, "-> ERRO", e)
