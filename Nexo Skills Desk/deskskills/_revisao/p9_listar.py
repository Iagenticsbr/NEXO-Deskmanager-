import re, json, urllib.request, ssl, time
src = open("live/served_8195.html", encoding="utf-8").read()
W95 = re.search(r'W95="([^"]+)"', src).group(1)
ctx = ssl.create_default_context()
def call(payload):
    t0 = time.time()
    r = urllib.request.Request(W95, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    body = urllib.request.urlopen(r, context=ctx, timeout=120).read().decode("utf-8", "replace")
    return body, time.time() - t0
body, dt = call({"acao": "Listar", "chaveOperador": "", "papel": ""})
print("tempo %.1fs tam %d" % (dt, len(body)))
try:
    d = json.loads(body)
    print("ok=", d.get("ok"), "erro=", d.get("erro"))
    dj = json.loads(d.get("dados_json") or "{}")
    print("rfqs", len(dj.get("rfqs", [])), "rcs_sem_rfq", len(dj.get("rcs_sem_rfq", [])), "keys", list(dj.keys()))
except Exception as e:
    print("parse erro", e, body[:300])
